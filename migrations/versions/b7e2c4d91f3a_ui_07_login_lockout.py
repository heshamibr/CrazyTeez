"""UI-07 login lockout: count wrong passwords and lock the account for 15 minutes

Revision ID: b7e2c4d91f3a
Revises: a10307bdf96a
Create Date: 2026-11-13 18:30:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b7e2c4d91f3a'
down_revision = 'a10307bdf96a'
branch_labels = None
depends_on = None


def upgrade():
    # Only adds two columns. Existing accounts start unlocked with 0 wrong tries.
    with op.batch_alter_table('users') as batch_op:
        batch_op.add_column(sa.Column(
            'failed_logins', sa.Integer(), server_default='0', nullable=False,
            comment='Wrong passwords in a row since the last successful login'))
        batch_op.add_column(sa.Column(
            'locked_until', sa.DateTime(timezone=True), nullable=True,
            comment='Login is refused until this time (UTC). Empty = not locked'))


def downgrade():
    with op.batch_alter_table('users') as batch_op:
        batch_op.drop_column('locked_until')
        batch_op.drop_column('failed_logins')
