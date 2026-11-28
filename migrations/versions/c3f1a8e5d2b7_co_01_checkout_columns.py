"""CO-01 checkout: colour and size on order items, Stripe payment ID on orders

Revision ID: c3f1a8e5d2b7
Revises: 9bd196c737e1
Create Date: 2026-11-27 19:30:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c3f1a8e5d2b7'
down_revision = '9bd196c737e1'
branch_labels = None
depends_on = None


def upgrade():
    # Empty is allowed so the orders made before checkout existed still fit.
    with op.batch_alter_table('order_items') as batch_op:
        batch_op.add_column(sa.Column(
            'colour', sa.String(length=30), nullable=True,
            comment='CO-01: colour bought, e.g. Black'))
        batch_op.add_column(sa.Column(
            'size', sa.String(length=20), nullable=True,
            comment='CO-01: size bought, e.g. M'))

    with op.batch_alter_table('orders') as batch_op:
        batch_op.add_column(sa.Column(
            'stripe_session_id', sa.String(length=255), nullable=True,
            comment="CO-01: Stripe's ID for the payment (cs_test_...). Unique, so one payment can't be saved as two orders"))
        batch_op.create_unique_constraint('uq_orders_stripe_session_id', ['stripe_session_id'])


def downgrade():
    with op.batch_alter_table('orders') as batch_op:
        batch_op.drop_constraint('uq_orders_stripe_session_id', type_='unique')
        batch_op.drop_column('stripe_session_id')

    with op.batch_alter_table('order_items') as batch_op:
        batch_op.drop_column('size')
        batch_op.drop_column('colour')
