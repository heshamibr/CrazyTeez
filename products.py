"""Gets products for the customer pages (UI-01 Browse, UI-03 Product Details).

Reads the products and product_stock tables that staff manage on the admin pages
(ADM-01, ADM-03) and hands each product to the pages in this shape:
    id, name, category, price, description
    images: list of {"url", "alt"}   (url is the photo's full link)
    stock:  {colour: {size: how many are left}}   e.g. {"Black": {"S": 3, "M": 0}}
A product with no stock set yet has stock == {} and shows as "Not available yet".
"""
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from db import db
from models import Product

# Category name in the URL -> name shown on the page
CATEGORIES = {
    "t-shirts": "T-Shirts",
    "hoodies": "Hoodies",
    "pants": "Pants",
    "accessories": "Accessories",
}

# The sizes and colours a product can come in. Same lists as the store filter (templates/filters.html),
# so everything staff set up in the stock grid (ADM-03) can be filtered by shoppers.
SIZES = ["S", "M", "L", "XL", "One Size"]
COLOURS = ["Black", "Red", "Purple", "Cream", "Navy", "White",
           "Grey", "Green", "Olive", "Blue", "Orange", "Natural"]


def _position(value, known):
    """Where value sits in a list like SIZES, so S comes before M. Unknown values go last."""
    return known.index(value) if value in known else len(known)


def _for_pages(product):
    """Turns a Product from the database into the dict the pages use (see the top of this file)."""
    rows = sorted(product.stock_rows,
                  key=lambda row: (_position(row.colour, COLOURS), _position(row.size, SIZES)))
    stock = {}
    for row in rows:
        stock.setdefault(row.colour, {})[row.size] = row.quantity
    return {
        "id": product.id,
        "name": product.name,
        "category": product.category,
        "price": float(product.price),  # the filters and templates work with plain numbers
        "description": product.description or "",
        "images": list(product.images or []),
        "stock": stock,
    }


def get_products(category=None):
    """Products in one category (e.g. "Hoodies"), or every product if category is None. Oldest first."""
    query = select(Product).options(selectinload(Product.stock_rows)).order_by(Product.id)
    if category is not None:
        query = query.where(Product.category == category)
    return [_for_pages(product) for product in db.session.scalars(query)]


def get_product(product_id):
    """One product by its id, or None if no product has that id."""
    product = db.session.get(Product, product_id)
    return _for_pages(product) if product else None


def category_slug(category):
    """The URL name for a category, e.g. "T-Shirts" -> "t-shirts"."""
    for slug, name in CATEGORIES.items():
        if name == category:
            return slug
    return None
