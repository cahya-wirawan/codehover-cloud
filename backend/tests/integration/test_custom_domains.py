"""Custom domains (T25; 06 `/projects/{pid}/domain`, `/domains/lookup`; 22 "Custom domains").

DNS answers come from a recorded fake; the API, the database rules and the worker's recheck are real.
"""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

from app.adapters.dns import FakeDns
from app.modules.projects import domains
from tests.integration.auth_support import FakeIdP, browser, ddl, unsafe
from tests.integration.conftest import needs_db
from tests.integration.test_github import FakeGitHub, github  # noqa: F401
from tests.integration.test_publication import address, publish, ready_build
from tests.integration.test_workspaces import NewUser, join, new_user  # noqa: F401

pytestmark = [pytest.mark.integration, needs_db]
TARGET = "sites.codehover.test"


def enable(app: Any, **extra: Any) -> FakeDns:
    app.state.settings = app.state.settings.model_copy(update={"custom_domain_target": TARGET, **extra})
    dns = FakeDns(a_records={TARGET: {"192.0.2.10"}})
    app.state.dns = dns
    return dns


async def lookup(app: Any, host: str) -> httpx.Response:
    async with browser(app) as visitor:  # anonymous, as on the customer's domain
        return await visitor.get("/api/v1/domains/lookup", params={"domain": host})


async def test_a_verified_domain_serves_the_public_site_and_is_rechecked(
    client: httpx.AsyncClient, idp: FakeIdP, github: FakeGitHub, new_user: NewUser
) -> None:
    owner, ws, project, build, app = await ready_build(client, idp, github)
    route = f"/api/v1/projects/{project}/domain"
    off = (await owner.get(route)).json()
    assert off == {"enabled": False, "target": None, "domain": None}
    disabled = await unsafe(owner, "PUT", route, json={"hostname": "docs.example.org"})
    assert disabled.status_code == 409 and disabled.json()["error"]["code"] == "CUSTOM_DOMAINS_DISABLED"

    dns = enable(app)
    host = f"docs.{secrets.token_hex(4)}.example.org"
    for bad in ("example.org", "not a host", "docs..example.org", "1.2.3.4", "x" * 70 + ".example.org"):
        refused = await unsafe(owner, "PUT", route, json={"hostname": bad})
        assert refused.status_code == 422 and refused.json()["error"]["code"] == "INVALID_DOMAIN", bad
    own = await unsafe(owner, "PUT", route, json={"hostname": f"x.{TARGET}"})
    assert own.status_code == 422 and own.json()["error"]["code"] == "DOMAIN_NOT_ALLOWED"
    editor = await new_user()
    await join(owner, ws, editor, "editor")
    assert (await unsafe(editor, "PUT", route, json={"hostname": host})).status_code == 403

    chosen = await unsafe(owner, "PUT", route, json={"hostname": host.upper() + "."})
    assert chosen.status_code == 200, chosen.text
    domain = chosen.json()["domain"]
    assert domain["hostname"] == host and domain["status"] == "pending" and domain["target"] == TARGET
    assert domain["txt_name"] == f"_codehover-challenge.{host}" and domain["serving"] is False
    token = domain["txt_value"]
    assert token.startswith("codehover-verify=")
    again = await unsafe(owner, "PUT", route, json={"hostname": host})
    assert again.json()["domain"]["txt_value"] == token  # the same hostname keeps its token

    verify = f"{route}/verify"
    assert (await unsafe(editor, "POST", verify)).status_code == 403
    missing = (await unsafe(owner, "POST", verify)).json()["domain"]
    assert missing["status"] == "pending" and missing["problem"] == "txt_missing"
    dns.txt_records[f"_codehover-challenge.{host}"] = ["unrelated", token]
    no_target = (await unsafe(owner, "POST", verify)).json()["domain"]
    assert no_target["problem"] == "target_missing"
    dns.cnames[host] = TARGET + "."
    verified = await unsafe(owner, "POST", verify)
    assert verified.status_code == 200, verified.text
    assert verified.json()["domain"]["status"] == "active"
    assert verified.json()["domain"]["serving"] is False  # the site is still private
    assert (await lookup(app, host)).status_code == 404

    slug = await address(owner, project)
    assert (
        await publish(owner, project, build_id=build, visibility="public", confirmation="API")
    ).status_code == 200
    found = await lookup(app, host.upper() + ".")
    assert found.status_code == 200 and f"{found.json()['owner']}/{found.json()['project']}" == slug
    assert (await owner.get(route)).json()["domain"]["serving"] is True
    assert ws not in found.text and project not in found.text  # no tenant identifiers

    # Another project already live with the hostname: verification answers DOMAIN_TAKEN.
    other = ddl(
        "INSERT INTO projects(workspace_id, repository_id, name, slug, tracked_ref)"
        " SELECT workspace_id, repository_id, 'Other', :s, tracked_ref FROM projects WHERE id = :p RETURNING id",
        p=project,
        s=f"other-{secrets.token_hex(3)}",
    )[0][0]
    other_route = f"/api/v1/projects/{other}/domain"
    assert (await unsafe(owner, "PUT", other_route, json={"hostname": host})).status_code == 200
    other_token = (await owner.get(other_route)).json()["domain"]["txt_value"]
    dns.txt_records[f"_codehover-challenge.{host}"].append(other_token)
    taken = await unsafe(owner, "POST", f"{other_route}/verify")
    assert taken.status_code == 409 and taken.json()["error"]["code"] == "DOMAIN_TAKEN"
    assert (await owner.get(other_route)).json()["domain"]["problem"] == "taken"

    # The worker's recheck: a resolver outage changes nothing; records gone -> failing (still served),
    # and after the grace period pending, which releases the hostname.
    sessions = app.state.sessions
    settings = app.state.settings
    start = datetime.now(UTC) + timedelta(hours=7)
    dns.unavailable.add(f"_codehover-challenge.{host}")
    await domains.recheck_due(sessions, settings, dns, now=start)
    state = (await owner.get(route)).json()["domain"]
    assert state["status"] == "active" and state["problem"] == "dns_unavailable"
    dns.unavailable.clear()
    dns.txt_records[f"_codehover-challenge.{host}"] = [other_token]
    await domains.recheck_due(sessions, settings, dns, now=start + timedelta(hours=7))
    state = (await owner.get(route)).json()["domain"]
    assert state["status"] == "failing" and state["problem"] == "txt_missing" and state["serving"] is True
    assert (await lookup(app, host)).status_code == 200
    await domains.recheck_due(sessions, settings, dns, now=start + timedelta(hours=7 + 73))
    state = (await owner.get(route)).json()["domain"]
    assert state["status"] == "pending" and state["serving"] is False
    assert (await lookup(app, host)).status_code == 404
    released = await unsafe(owner, "POST", f"{other_route}/verify")
    assert released.status_code == 200 and released.json()["domain"]["status"] == "active"

    # Withdrawn sites stop being served at once; removing a domain ends it.
    assert (await unsafe(owner, "PUT", other_route, json={"hostname": f"api.{host}"})).status_code == 200
    assert (await lookup(app, host)).status_code == 404  # replaced, so no longer live
    assert (await unsafe(owner, "DELETE", route)).status_code == 204
    assert (await unsafe(owner, "DELETE", route)).status_code == 404
    assert (await owner.get(route)).json()["domain"] is None
    actions = [
        row[0]
        for row in ddl(
            "SELECT action FROM audit_events WHERE workspace_id = :w AND action LIKE 'project.domain_%'"
            " ORDER BY created_at",
            w=ws,
        )
    ]
    assert actions == [
        "project.domain_set",
        "project.domain_verified",
        "project.domain_set",
        "project.domain_verified",
        "project.domain_set",
        "project.domain_removed",
    ]


async def test_paid_plan_required_when_billing_is_enforced(
    client: httpx.AsyncClient, idp: FakeIdP, github: FakeGitHub
) -> None:
    owner, _ws, project, _build, app = await ready_build(client, idp, github)
    enable(app, billing_enforced=True)
    refused = await unsafe(
        owner, "PUT", f"/api/v1/projects/{project}/domain", json={"hostname": "docs.example.org"}
    )
    assert refused.status_code == 402 and refused.json()["error"]["code"] == "PLAN_REQUIRED"


async def test_lookup_answers_nothing_while_disabled_or_unknown(
    client: httpx.AsyncClient, idp: FakeIdP, github: FakeGitHub
) -> None:
    _owner, _ws, _project, _build, app = await ready_build(client, idp, github)
    assert (await lookup(app, "docs.example.org")).status_code == 404
    enable(app)
    assert (await lookup(app, f"nobody.{secrets.token_hex(4)}.example.org")).status_code == 404
