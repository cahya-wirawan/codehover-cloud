"""Custom domains (T25; 06 `/projects/{pid}/domain`, 22 "Custom domains").

A project's admins choose one subdomain, such as docs.example.com, for its public site. They prove
control with a TXT record `_codehover-challenge.<hostname>` = `codehover-verify=<token>` and point the
hostname at the operator's CUSTOM_DOMAIN_TARGET (a CNAME, or the target's addresses when their DNS host
flattens it). After a successful check the domain is `active`: the edge's on-demand TLS may issue a
certificate for it (`GET /domains/lookup`), and the domain serves the site while the site is public.

The worker rechecks live domains every RECHECK; one whose records are gone is `failing` and keeps serving
for FAILING_GRACE, then returns to `pending`, which frees the hostname for whoever controls it now. A
resolver outage never demotes a domain. DNS lookups run with no transaction open.

With BILLING_ENFORCED, adding a domain needs a paid plan (Pro or Team).
"""

from __future__ import annotations

import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlsplit
from uuid import UUID

from sqlalchemy import exc, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.adapters.dns import DnsUnavailable, Resolver
from app.core.errors import ApiError
from app.core.settings import Settings
from app.core.tenancy import set_context
from app.modules.billing import service as billing
from app.modules.billing.plans import PAID
from app.modules.workspaces.access import Member, require_role
from app.modules.workspaces.service import audit

CHALLENGE_PREFIX = "_codehover-challenge."
TXT_PREFIX = "codehover-verify="
RECHECK = timedelta(hours=6)
FAILING_GRACE = timedelta(hours=72)
HOSTNAME = re.compile(r"([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.){2,}[a-z]([a-z0-9-]{0,61}[a-z0-9])?")
LIVE = ("active", "failing")

_SELECT = (
    "SELECT id, hostname, token, status, problem, created_at, checked_at, verified_at, failing_since"
    " FROM custom_domains WHERE workspace_id = :w"
)
_BY_PROJECT = _SELECT + " AND project_id = :p"
_BY_ID = _SELECT + " AND id = :id"


def enabled(settings: Settings) -> bool:
    return settings.custom_domain_target is not None


def _within(name: str, zone: str) -> bool:
    return name == zone or name.endswith("." + zone)


def normalize(raw: str, settings: Settings) -> str:
    """A hostname as stored: lower case, no trailing dot, internationalized names as their A-label."""
    name = raw.strip().rstrip(".").lower()
    try:
        name = name.encode("idna").decode("ascii")
    except UnicodeError as error:
        raise ApiError(422, "INVALID_DOMAIN", "Enter a domain name such as docs.example.com.") from error
    if len(name) > 253 or not HOSTNAME.fullmatch(name):
        raise ApiError(
            422,
            "INVALID_DOMAIN",
            "Enter a subdomain such as docs.example.com; top-level domains like example.com cannot be used.",
        )
    own = (urlsplit(settings.public_origin).hostname or "").lower()
    target = settings.custom_domain_target or ""
    if (own and _within(name, own)) or (target and _within(name, target)):
        raise ApiError(422, "DOMAIN_NOT_ALLOWED", "This domain belongs to the service itself.")
    return name


def _out(row: Any, settings: Settings, serving: bool) -> dict[str, Any]:
    return {
        "hostname": row.hostname,
        "status": row.status,
        "problem": row.problem,
        "txt_name": CHALLENGE_PREFIX + row.hostname,
        "txt_value": TXT_PREFIX + row.token,
        "target": settings.custom_domain_target,
        "serving": serving,
        "created_at": row.created_at,
        "checked_at": row.checked_at,
        "verified_at": row.verified_at,
        "failing_since": row.failing_since,
    }


async def _row(db: AsyncSession, workspace_id: UUID, project_id: UUID, *, lock: bool = False) -> Any:
    return (
        await db.execute(
            text((_BY_PROJECT + " FOR UPDATE") if lock else _BY_PROJECT),
            {"w": workspace_id, "p": project_id},
        )
    ).one_or_none()


async def serves(db: AsyncSession, hostname: str) -> tuple[str, str] | None:
    """The public site (owner handle, project slug) a live hostname serves, or None."""
    found = (
        await db.execute(text("SELECT owner, project FROM app_private.resolve_domain(:h)"), {"h": hostname})
    ).one_or_none()
    return (found.owner, found.project) if found is not None else None


async def describe(db: AsyncSession, settings: Settings, member: Member, project_id: UUID) -> dict[str, Any]:
    row = await _row(db, member.workspace_id, project_id)
    domain = None
    if row is not None:
        serving = row.status in LIVE and await serves(db, row.hostname) is not None
        domain = _out(row, settings, serving)
    return {"enabled": enabled(settings), "target": settings.custom_domain_target, "domain": domain}


def _require_enabled(settings: Settings) -> None:
    if not enabled(settings):
        raise ApiError(409, "CUSTOM_DOMAINS_DISABLED", "Custom domains are not offered by this service.")


async def set_domain(
    db: AsyncSession, settings: Settings, member: Member, project_id: UUID, raw: str
) -> dict[str, Any]:
    """Choose the project's domain (admins). A different hostname replaces the current one, which stops
    serving at once; the same hostname changes nothing."""
    require_role(member, "admin")
    _require_enabled(settings)
    hostname = normalize(raw, settings)
    if settings.billing_enforced:
        plan = (await billing.state(db, member.workspace_id, enforced=True)).plan
        if plan is None or plan.key not in PAID:
            raise ApiError(402, "PLAN_REQUIRED", "Custom domains need the Pro or Team plan.")
    current = await _row(db, member.workspace_id, project_id, lock=True)
    if current is not None and current.hostname == hostname:
        return await describe(db, settings, member, project_id)
    if current is not None:
        await db.execute(text("DELETE FROM custom_domains WHERE id = :id"), {"id": current.id})
    await db.execute(
        text(
            "INSERT INTO custom_domains(workspace_id, project_id, hostname, token, created_by)"
            " VALUES (:w, :p, :h, :t, :u)"
        ),
        {
            "w": member.workspace_id,
            "p": project_id,
            "h": hostname,
            "t": secrets.token_urlsafe(24),
            "u": member.user_id,
        },
    )
    await audit(
        db,
        member,
        "project.domain_set",
        "project",
        project_id,
        {"hostname": hostname, "replaced": current.hostname if current is not None else None},
    )
    await db.commit()
    await set_context(db, workspace_id=member.workspace_id, user_id=member.user_id)
    return await describe(db, settings, member, project_id)


async def remove(db: AsyncSession, member: Member, project_id: UUID) -> None:
    require_role(member, "admin")
    current = await _row(db, member.workspace_id, project_id, lock=True)
    if current is None:
        raise ApiError(404, "NOT_FOUND", "This project has no custom domain.")
    await db.execute(text("DELETE FROM custom_domains WHERE id = :id"), {"id": current.id})
    await audit(db, member, "project.domain_removed", "project", project_id, {"hostname": current.hostname})
    await db.commit()


async def check_records(dns: Resolver, hostname: str, token: str, target: str) -> str | None:
    """None when both records are in place, else the first problem: `txt_missing`, `target_missing` or
    `dns_unavailable`."""
    try:
        values = await dns.txt(CHALLENGE_PREFIX + hostname)
        if TXT_PREFIX + token not in (v.strip() for v in values):
            return "txt_missing"
        if await dns.cname(hostname) == target:
            return None
        # A DNS host that flattens CNAMEs answers with the target's addresses instead.
        mine = await dns.addresses(hostname)
        if mine and mine <= await dns.addresses(target):
            return None
        return "target_missing"
    except DnsUnavailable:
        return "dns_unavailable"


async def verify(
    db: AsyncSession, settings: Settings, dns: Resolver, member: Member, project_id: UUID
) -> dict[str, Any]:
    """Check the records now (admins). A pending domain becomes active when both are in place and no other
    project holds the hostname; a live one is rechecked like the worker would."""
    require_role(member, "admin")
    _require_enabled(settings)
    row = await _row(db, member.workspace_id, project_id)
    if row is None:
        raise ApiError(404, "NOT_FOUND", "This project has no custom domain.")
    await db.commit()  # no transaction across DNS lookups
    assert settings.custom_domain_target is not None
    problem = await check_records(dns, row.hostname, row.token, settings.custom_domain_target)
    await set_context(db, workspace_id=member.workspace_id, user_id=member.user_id)
    current = await _row(db, member.workspace_id, project_id, lock=True)
    if current is None or current.id != row.id:  # replaced or removed meanwhile
        await db.commit()
        await set_context(db, workspace_id=member.workspace_id, user_id=member.user_id)
        return await describe(db, settings, member, project_id)
    now = datetime.now(UTC)
    became_active = False
    if current.status == "pending":
        if (
            problem is None
            and (
                await db.execute(
                    text("SELECT app_private.domain_taken(:h, :p)"), {"h": current.hostname, "p": project_id}
                )
            ).scalar_one()
        ):
            problem = "taken"
        if problem is None:
            try:
                async with db.begin_nested():
                    await _activate(db, current.id, now)
                became_active = True
            except exc.IntegrityError:  # another project went live with it at the same moment
                problem = "taken"
        if not became_active:
            await _record(db, current.id, now, problem)
    else:
        await apply_recheck(db, current, problem, now)
    if became_active:
        await audit(
            db, member, "project.domain_verified", "project", project_id, {"hostname": current.hostname}
        )
    await db.commit()
    await set_context(db, workspace_id=member.workspace_id, user_id=member.user_id)
    result = await describe(db, settings, member, project_id)
    if problem == "taken":
        raise ApiError(
            409,
            "DOMAIN_TAKEN",
            "Another site already uses this domain. Once its owner removes it, or its records have been"
            " gone for three days, check again.",
        )
    return result


async def _activate(db: AsyncSession, domain_id: UUID, now: datetime) -> None:
    await db.execute(
        text(
            "UPDATE custom_domains SET status = 'active', problem = NULL, checked_at = :n,"
            " verified_at = :n, failing_since = NULL WHERE id = :id"
        ),
        {"id": domain_id, "n": now},
    )


async def _record(db: AsyncSession, domain_id: UUID, now: datetime, problem: str | None) -> None:
    await db.execute(
        text("UPDATE custom_domains SET problem = :pr, checked_at = :n WHERE id = :id"),
        {"id": domain_id, "n": now, "pr": problem},
    )


async def apply_recheck(db: AsyncSession, row: Any, problem: str | None, now: datetime) -> str:
    """A live domain's recheck: records in place → active; gone → failing, and after FAILING_GRACE back to
    pending (no longer served, hostname released). A resolver outage changes only the check time."""
    if problem == "dns_unavailable":
        await _record(db, row.id, now, problem)
        return str(row.status)
    if problem is None:
        await db.execute(
            text(
                "UPDATE custom_domains SET status = 'active', problem = NULL, checked_at = :n,"
                " failing_since = NULL WHERE id = :id"
            ),
            {"id": row.id, "n": now},
        )
        return "active"
    if row.status == "failing" and row.failing_since is not None and row.failing_since < now - FAILING_GRACE:
        await db.execute(
            text(
                "UPDATE custom_domains SET status = 'pending', problem = :pr, checked_at = :n,"
                " verified_at = NULL, failing_since = NULL WHERE id = :id"
            ),
            {"id": row.id, "n": now, "pr": problem},
        )
        return "pending"
    await db.execute(
        text(
            "UPDATE custom_domains SET status = 'failing', problem = :pr, checked_at = :n,"
            " failing_since = COALESCE(failing_since, :n) WHERE id = :id"
        ),
        {"id": row.id, "n": now, "pr": problem},
    )
    return "failing"


async def recheck_due(
    sessions: async_sessionmaker[AsyncSession],
    settings: Settings,
    dns: Resolver,
    now: datetime | None = None,
    limit: int = 50,
) -> dict[str, int]:
    """The worker's maintenance step: recheck live domains not checked within RECHECK."""
    counts = {"checked": 0, "failing": 0, "released": 0}
    if settings.custom_domain_target is None:
        return counts
    now = now or datetime.now(UTC)
    async with sessions() as db:
        due = (
            await db.execute(
                text("SELECT id, workspace_id FROM app_private.domains_due(:b, :l)"),
                {"b": now - RECHECK, "l": limit},
            )
        ).all()
        await db.commit()
    for item in due:
        async with sessions() as db:
            await set_context(db, workspace_id=item.workspace_id)
            row = (
                await db.execute(
                    text(_BY_ID),
                    {"w": item.workspace_id, "id": item.id},
                )
            ).one_or_none()
            await db.commit()
            if row is None or row.status not in LIVE:
                continue
            problem = await check_records(dns, row.hostname, row.token, settings.custom_domain_target)
            await set_context(db, workspace_id=item.workspace_id)
            current = (
                await db.execute(
                    text(_BY_ID + " FOR UPDATE"),
                    {"w": item.workspace_id, "id": item.id},
                )
            ).one_or_none()
            if current is None or current.status not in LIVE or current.token != row.token:
                await db.commit()
                continue
            outcome = await apply_recheck(db, current, problem, now)
            await db.commit()
            counts["checked"] += 1
            if outcome == "failing":
                counts["failing"] += 1
            elif outcome == "pending":
                counts["released"] += 1
    return counts
