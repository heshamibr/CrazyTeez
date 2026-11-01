"""UI-06 Filter Products (Taha).

The filter choices travel in the URL, for example:
    /category/hoodies?size=L&colour=Black&max_price=50

In Flask, request.args holds them like a dict:
    {"size": "L", "colour": "Black", "max_price": "50"}   (values are always text)

The browse route in app.py calls apply_filters() with the products in the current
category and shows whatever list comes back. Each product looks like the ones in
sample_products.py. Sizes and colours are in product["stock"], e.g.
    product["stock"] == {"Black": {"S": 3, "M": 0, "L": 8}}
"""


def apply_filters(products, args):
    """Return only the products that match the filters in args."""
    # TODO (Taha): keep only products matching args.get("size"), args.get("colour"), args.get("max_price")
    return products
