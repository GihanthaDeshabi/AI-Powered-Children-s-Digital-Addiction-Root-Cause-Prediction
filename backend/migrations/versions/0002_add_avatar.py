"""add the character a child picked"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

AVATARS = "'', 'maya', 'leo', 'zara', 'arjun', 'lily', 'omar', 'amara', 'kai'"


def upgrade() -> None:
    op.add_column("children", sa.Column("avatar", sa.String(length=10), server_default="", nullable=False))
    op.create_check_constraint(op.f("ck_children_avatar"), "children", f"avatar IN ({AVATARS})")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_children_avatar"), "children", type_="check")
    op.drop_column("children", "avatar")
