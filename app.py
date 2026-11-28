import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, abort, jsonify, redirect, render_template, request, session, url_for

import auth
import cart
import db
import filters
import models  # noqa: F401  (so migrations can see the models)
import products
import users
from errors import register_error_handlers
from routes import admin as admin_pages
from routes.admin import bp as admin_bp
from routes.cart import bp as cart_bp
from routes.checkout import bp as checkout_bp

load_dotenv()  # reads .env

app = Flask(__name__)
# Signs the login cookie so nobody can fake being logged in. Put a real one in .env.
app.secret_key = os.getenv("SECRET_KEY", "dev-only-secret")
app.permanent_session_lifetime = timedelta(minutes=30)

db.init_db(app)
register_error_handlers(app)

app.register_blueprint(admin_bp, url_prefix="/admin")
app.register_blueprint(cart_bp)  # UI-04 Shopping Cart: /cart, /cart/add, ...
app.register_blueprint(checkout_bp)  # CO-01 Safe Checkout: /checkout, /checkout/success, ...


@app.context_processor
def add_shared_values():
    # Available in every template: the category tabs, who is logged in, and how many things
    # are in the cart (base.html uses all three)
    return {"categories": products.CATEGORIES, "user": auth.current_user(),
            "cart_count": cart.count(),
            "search_text": request.args.get("q", "").strip()}  # UI-02 (the header search box)


@app.route("/health")
def health():
    return jsonify(db.status())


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
    items = filters.search_products(items, request.args.get("q"))  # UI-02 Product Search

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
        colour = colours[0] if colours else None  # first colour unless one was picked
    # e.g. {"S": 3, "M": 0, "L": 8, "XL": 2}. Empty when staff haven't set any stock yet (ADM-03).
    stock = product["stock"][colour] if colours else {}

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


# ADM-06 Staff Login & Permission
# Customers and staff use the same login page. Staff go to /admin after logging in.
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        user, error = users.try_login(request.form.get("email", ""), request.form.get("password", ""))
        if user:
            saved_cart = session.get("cart")  # logging in clears the session, but not the cart
            session.clear()
            if saved_cart:
                session["cart"] = saved_cart
            session["user_id"] = user.id
            session.permanent = True
            if user.role == "admin":
                auth.log_change("Logged in")
            # Go back to the page they were trying to open (only pages on this site)
            next_page = request.args.get("next", "")
            if next_page.startswith("/") and not next_page.startswith("//"):
                return redirect(next_page)
            if user.role == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("browse"))
    logged_out = request.method == "GET" and request.args.get("logged_out") == "1"
    return render_template("login.html", error=error, logged_out=logged_out)

@app.route("/register", methods=["GET","POST"])
def register():
    error = None 
    if request.method == "POST":
        name = request.form.get("name", "")
        email = request.form.get("email", "")
        password = request.form.get("password","")
        confirm_pasword = request.form.get("confirm_password", "")

        if password != confirm_pasword:
            error = "Passwords do not match"
        else:
            try:
                users.create_user(name, email, password)
                return redirect(url_for("login"))
            except ValueError as e:
                error = str(e)
    return render_template("register.html", error =error)

@app.route("/account")
def account():
    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("login", next=request.path))

    user = users.check_user(user_id)  

    if not user:
        session.clear()
        return redirect(url_for("login"))

    orders = users.get_user_orders(user.id)
    return render_template("account.html", user=user, orders=orders)


@app.route("/logout", methods=["POST"])
def logout():
    user = auth.current_user()
    if user is not None and user.role == "admin":
        auth.log_change("Logged out")
    session.clear()
    return redirect(url_for("login", logged_out=1))


@app.route("/admin")
@auth.staff_required
def admin_dashboard():
    # ADM-01: the Products table. The add/edit/delete pages are in routes/admin.py.
    product_list = admin_pages.all_products()
    stock = {p.id: admin_pages.stock_by_size(p) for p in product_list}
    return render_template("admin.html", products=product_list, stock=stock,
                           changes=auth.recent_changes())


@app.errorhandler(403)
def staff_only(error):
    return render_template("forbidden.html"), 403


@app.errorhandler(404)
def page_not_found(error):
    return render_template("not_found.html"), 404


if __name__ == "__main__":
    app.run(debug=True, port=5001)