"""Signing in with a code sent by email: allowed emails, codes and sessions.

Revision ID: 0005
Revises: 0004
"""
from pathlib import Path

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).parents[1] / "sql" / "0005_sign_in.sql").read_text())


def downgrade() -> None:
    op.execute("DROP TABLE web_sessions; DROP TABLE sign_in_codes; DROP TABLE family_emails;")
