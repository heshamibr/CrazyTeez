"""ADM-01 Manage Products and ADM-03 Manage Inventory: the staff pages.

Every page here is under /admin and only opens for staff (see require_staff below).
Every change is written to admin_changes.log with who made it (auth.log_change).

    /admin                        product list (the route itself is in app.py)
    /admin/products/new           add a product
    /admin/products/<id>/edit     edit a product, add or remove its photos, see its stock grid
    /admin/products/<id>/stock    save the stock grid (ADM-03)
    /admin/products/<id>/delete   asks "are you sure?", then deletes
"""
from decimal import Decimal, InvalidOperation

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

import auth
import photos
import products
from db import db
from models import Product, ProductStock

bp = Blueprint("admin", __name__)

MAX_PRICE = Decimal("99999999.99")  # the most the price column can hold
MAX_STOCK = 1_000_000  # the most one box in the stock grid accepts


@bp.before_request
def require_staff():
    """Same rule as auth.staff_required, for every page in this file."""
    user = auth.current_user()
    if user is None:
        return redirect(url_for("login", next=request.path))  # not logged in
    if user.role != "admin":
        abort(403)  # logged in, but not staff


def all_products():
    """Every product, A to Z, for the dashboard's Products table."""
    return db.session.scalars(select(Product).order_by(Product.name)).all()


def stock_by_size(product):
    """How many are left per size, all colours added up. e.g. {"S": 8, "M": 16}"""
    totals = {}
    for row in product.stock_rows:
        totals[row.size] = totals.get(row.size, 0) + row.quantity
    # Same left-to-right order as the grid: S, M, L, XL, One Size
    return {size: totals[size] for size in products.SIZES if size in totals}


def stock_grid(product):
    """The product's stock as {colour: {size: how many left}}. Combinations it isn't sold in are missing."""
    grid = {}
    for row in product.stock_rows:
        grid.setdefault(row.colour, {})[row.size] = row.quantity
    return grid


def read_form(product_id=None):
    """Reads the add/edit form. Returns (values, errors).

    values: what was typed, cleaned up. errors: {field name: message to show under that field}.
    product_id is the product being edited (None when adding), so its own code isn't called a duplicate.
    """
    values = {
        "sku": request.form.get("sku", "").strip(),
        "name": request.form.get("name", "").strip(),
        "category": request.form.get("category", ""),
        "price": request.form.get("price", "").strip(),
        "description": request.form.get("description", "").strip(),
        "photo_alt": request.form.get("photo_alt", "").strip(),
    }
    errors = {}

    if not values["sku"]:
        errors["sku"] = "Enter a product code, for example TEE-001."
    elif len(values["sku"]) > 64:
        errors["sku"] = "The product code can be up to 64 characters."
    else:
        other = db.session.scalar(select(Product).where(Product.sku == values["sku"]))
        if other is not None and other.id != product_id:
            errors["sku"] = f'That code is already used by "{other.name}". Each product needs its own code.'

    if not values["name"]:
        errors["name"] = "Enter a name."
    elif len(values["name"]) > 30:
        errors["name"] = "The name can be up to 30 characters."

    if values["category"] not in products.CATEGORIES.values():
        errors["category"] = "Pick a category."

    try:
        price = Decimal(values["price"])
        if not price.is_finite():
            raise InvalidOperation
        if price < 0:
            errors["price"] = "The price can't be negative."
        elif price > MAX_PRICE:
            errors["price"] = "That price is too big."
        elif price != price.quantize(Decimal("0.01")):
            errors["price"] = "Use at most 2 decimal places, for example 19.99."
    except InvalidOperation:
        errors["price"] = "Enter a price as a number, for example 19.99."

    photo = request.files.get("photo")
    if photo and photo.filename:
        if not values["photo_alt"]:
            errors["photo_alt"] = "Describe the photo, for example: Black t-shirt with a white spiral print."
        elif len(values["photo_alt"]) > 150:
            errors["photo_alt"] = "The description can be up to 150 characters."

    return values, errors


def upload_chosen_photo(values, errors):
    """Uploads the photo picked on the form, if any, once everything else is valid.

    Returns {"url", "alt"} for products.images, or None. Adds to errors if the upload is refused.
    """
    photo = request.files.get("photo")
    if errors or not photo or not photo.filename:
        return None
    try:
        return {"url": photos.upload_photo(photo), "alt": values["photo_alt"]}
    except photos.PhotoError as error:
        errors["photo"] = str(error)
        return None


def show_form(product, values, errors, stock_typed=None, stock_errors=None):
    """The add/edit page. stock_typed and stock_errors are only set when the stock grid had mistakes:
    what was typed in each box {"colourNumber_sizeNumber": text}, and which boxes are wrong."""
    stock_errors = stock_errors or {}
    # 400 = "the form had mistakes", so the browser doesn't treat it as saved
    return render_template(
        "admin_product_form.html", product=product, values=values, errors=errors,
        category_names=list(products.CATEGORIES.values()),
        sizes=products.SIZES, colours=products.COLOURS,
        stock=stock_grid(product) if product else {},
        stock_typed=stock_typed, stock_errors=stock_errors,
    ), (400 if errors or stock_errors else 200)


@bp.route("/products/new", methods=["GET", "POST"])
def add_product():
    if request.method == "GET":
        return show_form(None, {}, {})

    values, errors = read_form()
    new_photo = upload_chosen_photo(values, errors)
    if errors:
        return show_form(None, values, errors)

    product = Product(
        sku=values["sku"], name=values["name"], category=values["category"],
        price=Decimal(values["price"]), description=values["description"] or None,
        images=[new_photo] if new_photo else [],
    )
    db.session.add(product)
    try:
        db.session.commit()
    except IntegrityError:  # someone else saved the same product code a moment ago
        db.session.rollback()
        if new_photo:
            photos.delete_photo(new_photo["url"])
        errors["sku"] = "That code was just taken by another product. Pick a different one."
        return show_form(None, values, errors)

    auth.log_change(f'Added product {product.id} "{product.name}" (code {product.sku}, '
                    f'{product.category}, ${product.price:.2f}, {len(product.images)} photo(s))')
    flash(f'Added "{product.name}". You can add more photos below.')
    return redirect(url_for("admin.edit_product", product_id=product.id))


@bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
def edit_product(product_id):
    product = db.get_or_404(Product, product_id)
    if request.method == "GET":
        return show_form(product, {}, {})

    values, errors = read_form(product_id=product.id)
    new_photo = upload_chosen_photo(values, errors)
    if errors:
        return show_form(product, values, errors)

    # Work out what changed, for the log
    changes = []
    new = {
        "sku": values["sku"], "name": values["name"], "category": values["category"],
        "price": Decimal(values["price"]), "description": values["description"] or None,
    }
    for field, label in [("sku", "code"), ("name", "name"), ("category", "category"), ("price", "price")]:
        old = getattr(product, field)
        if old != new[field]:
            changes.append(f"{label} {old} -> {new[field]}")
            setattr(product, field, new[field])
    if (product.description or None) != new["description"]:
        changes.append("description changed")
        product.description = new["description"]

    # Photos: drop the ticked ones, then add the new one at the end
    remove = {int(n) for n in request.form.getlist("remove_photo") if n.isdigit()}
    kept = [image for n, image in enumerate(product.images) if n not in remove]
    removed = [image for n, image in enumerate(product.images) if n in remove]
    if removed:
        changes.append(f"removed {len(removed)} photo(s)")
    if new_photo:
        kept.append(new_photo)
        changes.append("added a photo")
    if removed or new_photo:
        product.images = kept  # a new list, so the database notices the change

    if not changes:
        flash("Nothing was changed.")
        return redirect(url_for("admin.edit_product", product_id=product.id))

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if new_photo:
            photos.delete_photo(new_photo["url"])
        errors["sku"] = "That code was just taken by another product. Pick a different one."
        return show_form(product, values, errors)

    for image in removed:
        photos.delete_photo(image["url"])
    auth.log_change(f'Edited product {product.id} "{product.name}": ' + ", ".join(changes))
    flash(f'Saved "{product.name}".')
    return redirect(url_for("admin.edit_product", product_id=product.id))


@bp.post("/products/<int:product_id>/stock")
def set_stock(product_id):
    """ADM-03: saves the stock grid on the edit page.

    Each box is one colour + size. A number = how many are left (0 = sold out).
    An empty box = the product isn't sold in that colour and size at all.
    """
    product = db.get_or_404(Product, product_id)

    # Read every box: wanted = {(colour, size): number}
    wanted, typed, stock_errors = {}, {}, {}
    for c, colour in enumerate(products.COLOURS):
        for s, size in enumerate(products.SIZES):
            text = request.form.get(f"stock_{c}_{s}", "").strip()
            typed[f"{c}_{s}"] = text
            if text == "":
                continue
            if not text.isdecimal() or int(text) > MAX_STOCK:
                stock_errors[f"{c}_{s}"] = f"{colour}, {size}"
            else:
                wanted[(colour, size)] = int(text)
    if stock_errors:
        return show_form(product, {}, {}, stock_typed=typed, stock_errors=stock_errors)

    # Compare with what is saved, and change only what is different
    changes = []
    saved = {(row.colour, row.size): row for row in product.stock_rows}
    for key, row in saved.items():
        if key not in wanted:
            changes.append(f"{key[0]} {key[1]} removed (was {row.quantity})")
            db.session.delete(row)
        elif row.quantity != wanted[key]:
            changes.append(f"{key[0]} {key[1]} {row.quantity} -> {wanted[key]}")
            row.quantity = wanted[key]
    for key, quantity in wanted.items():
        if key not in saved:
            changes.append(f"{key[0]} {key[1]} added ({quantity})")
            product.stock_rows.append(ProductStock(colour=key[0], size=key[1], quantity=quantity))

    if changes:
        db.session.commit()
        auth.log_change(f'Set stock of product {product.id} "{product.name}": ' + ", ".join(changes))
        flash(f'Saved stock for "{product.name}".')
    else:
        flash("No stock numbers were changed.")
    return redirect(url_for("admin.edit_product", product_id=product.id) + "#stock")


@bp.route("/products/<int:product_id>/delete", methods=["GET", "POST"])
def delete_product(product_id):
    product = db.get_or_404(Product, product_id)
    if request.method == "GET":
        return render_template("admin_product_delete.html", product=product)

    name, sku, images = product.name, product.sku, list(product.images)
    db.session.delete(product)  # its stock rows go with it
    try:
        db.session.commit()
    except IntegrityError:
        # Customers have ordered it (CO-01): their orders still point at this product,
        # so the database refuses. Nothing is deleted, photos included.
        db.session.rollback()
        flash(f'Can\'t delete "{name}" because customers have ordered it, and their orders need it. '
              "To stop selling it, set its stock to 0.")
        return redirect(url_for("admin.edit_product", product_id=product_id))
    for image in images:
        photos.delete_photo(image["url"])
    auth.log_change(f'Deleted product {product_id} "{name}" (code {sku})')
    flash(f'Deleted "{name}".')
    return redirect(url_for("admin_dashboard"))
