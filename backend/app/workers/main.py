"""`python -m app.workers.main`: task consumer (04). Refuses to start without network isolation on Linux.

Beside the consumer, a maintenance loop purges due deletions (app.jobs.purge), processes Stripe webhook
receipts and applies the billing hosting rules (app.modules.billing.sync), sends owner notices
(app.modules.notices.delivery), hourly sweeps retention
(app.jobs.retention) and daily reconciles billing with the provider, with the same runtime role, object
store and tenant context rules as every stage."""

from __future__ import annotations

import asyncio
import contextlib
import ctypes
import logging
import sys
import time

import aio_pika
from pydantic import ValidationError

from app.adapters.billing import billing_provider
from app.adapters.dns import Resolver, SystemResolver
from app.adapters.email import Mailer
from app.adapters.email.smtp import SmtpMailer
from app.core import metrics
from app.core.settings import Settings, get_settings
from app.engine import indexers, sandbox
from app.jobs import retention
from app.jobs.envelope import TaskEnvelope
from app.jobs.purge import purge_due
from app.jobs.queue import topology
from app.jobs.runner import process
from app.jobs.runtime import build_runtime
from app.jobs.stages import Runtime
from app.modules.billing import sync as billing_sync
from app.modules.notices import delivery as notices
from app.modules.projects import domains, pushes
from app.workers._shell import run

logger = logging.getLogger("app.workers.main")
MAINTENANCE_SECONDS = 30.0
RETENTION_SECONDS = 3600.0
RECONCILE_SECONDS = 86400.0


def _not_dumpable() -> None:
    """PR_SET_DUMPABLE=0: same-UID processes (the sandboxed parser) can neither ptrace this worker nor read
    its /proc/<pid>/environ, which holds database, broker and storage credentials."""
    if sys.platform == "linux":
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.prctl(4, 0, 0, 0, 0) != 0:  # PR_SET_DUMPABLE
            raise OSError(ctypes.get_errno(), "PR_SET_DUMPABLE failed")


def mailer(settings: Settings) -> Mailer | None:
    """The SMTP relay for owner notices; None when SMTP_HOST is unset (notices are recorded, not sent)."""
    if settings.smtp_host is None or settings.smtp_from is None:
        return None
    return SmtpMailer(
        settings.smtp_host,
        settings.smtp_port,
        settings.smtp_from,
        tls=settings.smtp_tls,
        username=settings.smtp_username,
        password=settings.smtp_password.get_secret_value() if settings.smtp_password else None,
    )


async def maintenance(
    runtime: Runtime,
    stop: asyncio.Event,
    settings: Settings | None = None,
    provider: billing_sync.Provider | None = None,
    mail: Mailer | None = None,
    dns: Resolver | None = None,
) -> None:
    last_sweep = 0.0
    last_reconcile = time.monotonic()  # the first reconciliation runs a day after start
    while not stop.is_set():
        try:
            await purge_due(runtime.sessions, runtime.store)
            if settings is not None:
                counts = await pushes.process_due(
                    pushes.PushRuntime(runtime.sessions, settings, runtime.catalog)
                )
                if counts:
                    logger.info("push requests processed", extra=counts)
            if settings is not None and provider is not None:
                counts = await billing_sync.process_pending(runtime.sessions, provider, settings)
                if counts:
                    logger.info("stripe receipts processed", extra=counts)
                if time.monotonic() - last_reconcile >= RECONCILE_SECONDS:
                    logger.info(
                        "billing reconciled",
                        extra=await billing_sync.reconcile(runtime.sessions, provider, settings),
                    )
                    last_reconcile = time.monotonic()
            if settings is not None:
                counts = await notices.deliver_due(runtime.sessions, mail, settings)
                if counts:
                    logger.info("owner notices processed", extra=counts)
            if settings is not None and dns is not None:
                counts = await domains.recheck_due(runtime.sessions, settings, dns)
                if counts["checked"]:
                    logger.info("custom domains rechecked", extra=counts)
            if time.monotonic() - last_sweep >= RETENTION_SECONDS:
                counts = await retention.sweep(runtime.sessions, runtime.store)
                counts["billing_hosting"] = await billing_sync.sweep_hosting(
                    runtime.sessions, enforced=settings is not None and settings.billing_enforced
                )
                last_sweep = time.monotonic()
                logger.info("retention swept", extra=counts)
        except Exception:
            logger.exception("maintenance cycle failed")
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), timeout=MAINTENANCE_SECONDS)


async def body(stop: asyncio.Event) -> None:
    _not_dumpable()
    settings = get_settings()
    metrics.serve(settings.metrics_port)
    runtime, http = build_runtime(settings, "worker")
    report = await sandbox.self_check(allow_unsandboxed=runtime.allow_unsandboxed)
    logger.info("sandbox verified", extra={"isolated": report.get("isolated")})
    if runtime.indexers is not None:  # T23: the indexer profile is checked the same way, and fails closed
        await indexers.self_check(runtime.indexers, allow_unsandboxed=runtime.allow_unsandboxed)
        logger.info("indexer sandbox verified", extra={"versions": indexers.versions(runtime.indexers)})
    assert settings.amqp_url is not None, "AMQP_URL is required"
    connection = await aio_pika.connect_robust(settings.amqp_url.get_secret_value())
    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)  # expensive tasks: one at a time per worker
        _, queue = await topology(channel)

        async def on_message(message: aio_pika.abc.AbstractIncomingMessage) -> None:
            try:
                envelope = TaskEnvelope.model_validate_json(message.body)
            except ValidationError:
                logger.warning("invalid task envelope dropped", extra={"message_id": message.message_id})
                await message.reject(requeue=False)  # poison message -> dead-letter exchange
                return
            outcome = await process(runtime, envelope)
            logger.info("task processed", extra={"task_id": str(envelope.task_id), "outcome": outcome})
            await message.ack()  # after the SQL outcome is durable; never requeue

        tag = await queue.consume(on_message)
        housekeeping = asyncio.create_task(
            maintenance(
                runtime, stop, settings, billing_provider(settings, http), mailer(settings), SystemResolver()
            )
        )
        logger.info("process ready", extra={"role": "worker"})
        await stop.wait()
        await housekeeping
        with contextlib.suppress(Exception):
            await queue.cancel(tag)
    await http.aclose()


if __name__ == "__main__":
    run("worker", body)
