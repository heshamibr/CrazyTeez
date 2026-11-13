from db import db
from werkzeug.security import generate_password_hash, check_password_hash

class Product(db.Model):
    __tablename__ = "products"


    id = db.Column(db.Integer, primary_key = True)
    sku = db.Column(db.String(64), unique=True, nullable=False)
    name = db.Column(db.String(30), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Numeric(precision=10, scale=2, asdecimal=True), nullable = False)
    # Which store tab the product shows under. Same names as CATEGORIES in products.py.
    category = db.Column(
        db.String(20), nullable=False,
        comment="Store tab: T-Shirts, Hoodies, Pants or Accessories",
    )
    # The product's photos, in the order shown: [{"url": "https://...", "alt": "what the photo shows"}]
    images = db.Column(
        db.JSON, nullable=False, server_default="[]",
        comment='Photos in display order: [{"url": link to the photo, "alt": description for screen readers}]',
    )
    created_at = db.Column(db.DateTime, server_default = db.func.now(), nullable = False)
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())

    # Stock per colour and size (ADM-03). Deleting a product deletes its stock rows too.
    stock_rows = db.relationship(
        "ProductStock", back_populates="product",
        cascade="all, delete-orphan", passive_deletes=True,
    )

    __table_args__ = (
        db.CheckConstraint("price >= 0", name="ck_products_price_nonnegative"),
        db.CheckConstraint(
            "category in ('T-Shirts', 'Hoodies', 'Pants', 'Accessories')",
            name="ck_products_category",
        ),
    )


class ProductStock(db.Model):
    """ADM-03 Manage Inventory: how many are left of one product in one colour and size.

    One row per product + colour + size, e.g. (Spiral Tee, Red, M, 0).
    A product's colours and sizes are whatever rows it has here. 0 left = sold out.
    """
    __tablename__ = "product_stock"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False,
        comment="Which product (products.id)",
    )
    colour = db.Column(db.String(30), nullable=False, comment="e.g. Red")
    size = db.Column(db.String(20), nullable=False, comment="e.g. M, XL, One Size")
    quantity = db.Column(
        db.Integer, nullable=False, server_default="0",
        comment="How many are left. 0 = sold out",
    )

    product = db.relationship("Product", back_populates="stock_rows")

    __table_args__ = (
        db.UniqueConstraint("product_id", "colour", "size", name="uq_product_stock_product_colour_size"),
        db.CheckConstraint("quantity >= 0", name="ck_product_stock_quantity_nonnegative"),
        {"comment": "Stock per product, colour and size (ADM-03). One row each."},
    )

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer", server_default="customer")
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), nullable=False)

    # UI-07: lock the login for 15 minutes after 5 wrong passwords in a row (see users.try_login)
    failed_logins = db.Column(
        db.Integer, nullable=False, server_default="0",
        comment="Wrong passwords in a row since the last successful login",
    )
    locked_until = db.Column(
        db.DateTime(timezone=True),
        comment="Login is refused until this time (UTC). Empty = not locked",
    )

    __table_args__ = (
        db.CheckConstraint("role in ('customer', 'admin')", name="ck_users_role"),
    )

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)