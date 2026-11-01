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


@app.errorhandler(404)
def page_not_found(error):
    return render_template("not_found.html"), 404


if __name__ == "__main__":
    app.run(debug=True, port=5001)
