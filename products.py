"""Gets products for the customer pages (UI-01 Browse, UI-03 Product Details).

For now this uses the sample products in sample_products.py. When Humza's
products table is ready, only this file changes (the pages stay the same).
"""
from sample_products import SAMPLE_PRODUCTS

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


def get_products(category=None):
    """Products in one category (e.g. "Hoodies"), or every product if category is None."""
    return [p for p in SAMPLE_PRODUCTS if category is None or p["category"] == category]


def get_product(product_id):
    """One product by its id, or None if no product has that id."""
    for product in SAMPLE_PRODUCTS:
        if product["id"] == product_id:
            return product
    return None


def category_slug(category):
    """The URL name for a category, e.g. "T-Shirts" -> "t-shirts"."""
    for slug, name in CATEGORIES.items():
        if name == category:
            return slug
    return None
