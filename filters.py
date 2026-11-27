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
import re


def _to_number(text):
    """Turn text like "49.99" into a number, or None if it is missing or not a number."""
    if text is None:
        return None
    try:
        value = float(str(text).strip())
    except ValueError:
        return None
    if value != value or value in (float("inf"), float("-inf")):
        return None
    return value


def _chosen(args, name):
    """All the non-blank values for one filter name (e.g. every ticked size), lower-cased, as a set."""
    return {v.strip().lower() for v in args.getlist(name) if v.strip()}


def _price_ok(product, min_price, max_price):
    """True if the product's price is between min_price and max_price (a bound of None is ignored)."""
    price = product["price"]
    if min_price is not None and price < min_price:
        return False
    if max_price is not None and price > max_price:
        return False
    return True


def _colour_size_ok(product, colours, sizes):
    """True if the product has a chosen colour that lists a chosen size.

    Stock is {colour: {size: count}}, so the size has to belong to that same colour.
    Sold-out items still match (they are shown with a "Sold out" label).
    """
    if not colours and not sizes:
        return True
    for colour, size_stock in product["stock"].items():
        if colours and colour.lower() not in colours:
            continue
        if not sizes or any(size.lower() in sizes for size in size_stock):
            return True
    return False


def apply_filters(products, args):
    """Return only the products that match the filters in args."""
    colours = _chosen(args, "colour")
    sizes = _chosen(args, "size")
    min_price = _to_number(args.get("min_price"))
    max_price = _to_number(args.get("max_price"))

    return [
        product
        for product in products
        if _price_ok(product, min_price, max_price)
        and _colour_size_ok(product, colours, sizes)
    ]


def _words(text):
    """Lower-case words with punctuation dropped: "T-Shirts, black" -> ["t", "shirts", "black"]."""
    return re.findall(r"[a-z0-9]+", (text or "").lower())


def search_products(products, text):
    """UI-02 Product Search: keep products where every typed word starts a word in the
    product's name, description, category or colours ("hood" finds "hoodie"; "white shirt"
    finds a white T-Shirt)."""
    typed = _words(text)
    if not typed:
        return products

    matches = []
    for product in products:
        in_name = _words(product["name"])
        elsewhere = _words(f'{product["description"]} {product["category"]} {" ".join(product["stock"])}')
        if all(any(w.startswith(t) for w in in_name + elsewhere) for t in typed):
            name_hits = sum(any(w.startswith(t) for w in in_name) for t in typed)
            matches.append((-name_hits, product))
    matches.sort(key=lambda match: match[0])  
    return [product for _, product in matches]
