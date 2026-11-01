from flask import Flask, abort, render_template, request

import filters
import products

app = Flask(__name__)


@app.context_processor
def add_categories():
    # Makes the category list available in every template (base.html uses it for the tabs)
    return {"categories": products.CATEGORIES}


# UI-01 Browse Clothing
# "/" shows every product, "/category/hoodies" shows just hoodies.
@app.route("/", defaults={"slug": "all"})
@app.route("/category/<slug>")
def browse(slug):
    if slug == "all":
        category = None
    elif slug in products.CATEGORIES:
        category = products.CATEGORIES[slug]
    else:
        abort(404)  # e.g. /category/shoes

    items = products.get_products(category)
    items = filters.apply_filters(items, request.args)  # Taha's filters (UI-06)

    return render_template(
        "browse.html",
        products=items,
        heading=category or "All Clothing",
        active_category=slug,
    )


# UI-03 Product Details
# e.g. /product/1?colour=Red
# The colour buttons are links that change ?colour= (the stock and sold-out sizes change with it)
@app.route("/product/<int:product_id>")
def product_details(product_id):
    product = products.get_product(product_id)
    if product is None:
        abort(404)

    colours = list(product["stock"])  # e.g. ["Black", "Red", "Purple"]
    colour = request.args.get("colour")
    if colour not in colours:
        colour = colours[0]  # first colour unless one was picked
    stock = product["stock"][colour]  # e.g. {"S": 3, "M": 0, "L": 8, "XL": 2}

    # ?image= picks which photo is shown big (when a product has more than one)
    images = product["images"]
    image_number = request.args.get("image", 0, type=int)
    if not 0 <= image_number < len(images):
        image_number = 0

    return render_template(
        "product.html",
        product=product,
        colours=colours,
        colour=colour,
        stock=stock,
        images=images,
        image_number=image_number,
        active_category=products.category_slug(product["category"]),
    )


@app.errorhandler(404)
def page_not_found(error):
    return render_template("not_found.html"), 404


if __name__ == "__main__":
    app.run(debug=True, port=5001)
