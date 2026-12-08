"""Name the categories.name unique constraint

Revision ID: c3f1e8a92d47
Revises: 15a240b0b4fe
Create Date: 2026-12-07 12:00:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "c3f1e8a92d47"
down_revision = "15a240b0b4fe"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TABLE categories RENAME CONSTRAINT categories_name_key TO uq_categories_name")


def downgrade():
    op.execute("ALTER TABLE categories RENAME CONSTRAINT uq_categories_name TO categories_name_key")
