"""Custom domains (T25, P2; 06, 22): an admin serves the project's public site at one subdomain they
prove with a DNS TXT record and point at CUSTOM_DOMAIN_TARGET.

The DDL lives beside this file as reviewable SQL (0045_custom_domains.sql / _down.sql).

Revision ID: 0045
Revises: 0044
Create Date: 2026-12-10
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from alembic import op

revision: str = "0045"
down_revision: str | Sequence[str] | None = "0044"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

HERE = Path(__file__).resolve().parent


def _run(name: str) -> None:
    # Raw DB-API cursor with no parameters: psycopg then sends the file as one simple-query batch
    # (multiple statements, DO blocks) and does not parse `%` in LIKE patterns as placeholders.
    # It runs inside Alembic's migration transaction, so a failure rolls back completely.
    cursor = op.get_bind().connection.cursor()
    try:
        cursor.execute((HERE / name).read_text())
    finally:
        cursor.close()


def upgrade() -> None:
    _run("0045_custom_domains.sql")


def downgrade() -> None:
    _run("0045_custom_domains_down.sql")
