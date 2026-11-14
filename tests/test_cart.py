"""UI-04 Shopping Cart tests."""
import pytest
from sqlalchemy import update

from conftest import CUSTOMER, login
from db import db
from models import Product, ProductStock

_, EMAIL, PASSWORD = CUSTOMER


@pytest.fixture
def shop(app):
    """Two products. Returns their ids.

    Tee ($19.99):    Black S=3, M=0 (sold out), L=25     Red S=5
    Hoodie ($49.99): Grey M=2
    """
    with app.app_context():
        tee = Product(sku="TEE-1", name="Spiral Tee", category="T-Shirts", price=19.99,
                      description="A tee", images=[])
        hoodie = Product(sku="HOOD-1", name="Classic Hoodie", category="Hoodies", price=49.99,
                         description="A hoodie", images=[])
        db.session.add_all([tee, hoodie])
        db.session.flush()
        for product, colour, size, quantity in [
            (tee, "Black", "S", 3), (tee, "Black", "M", 0), (tee, "Black", "L", 25),
            (tee, "Red", "S", 5), (hoodie, "Grey", "M", 2),
        ]:
            db.session.add(ProductStock(product_id=product.id, colour=colour, size=size, quantity=quantity))
        db.session.commit()
        return {"tee": tee.id, "hoodie": hoodie.id}


def add(client, product_id, colour="Black", size="S", quantity=1, follow=False):
    data = {"product_id": product_id, "colour": colour, "quantity": quantity}
    if size is not None:
        data["size"] = size
    return client.post("/cart/add", data=data, follow_redirects=follow)


def cart_of(client):
    with client.session_transaction() as session:
        return session.get("cart", [])


def set_stock(app, product_id, colour, size, quantity):
    with app.app_context():
        db.session.execute(
            update(ProductStock)
            .where(ProductStock.product_id == product_id, ProductStock.colour == colour, ProductStock.size == size)
            .values(quantity=quantity))
        db.session.commit()


# ----- The cart page -----

def test_empty_cart_says_so(client):
    page = client.get("/cart")
    assert page.status_code == 200
    assert b"Your cart is empty" in page.data


def test_guests_can_use_the_cart_without_logging_in(client, shop):
    page = add(client, shop["tee"], follow=True)
    assert page.status_code == 200
    assert b"Spiral Tee" in page.data


def test_cart_shows_item_details_and_subtotal(client, shop):
    add(client, shop["tee"], "Black", "S", 2)
    add(client, shop["hoodie"], "Grey", "M", 1)
    page = client.get("/cart").data
    assert b"Spiral Tee" in page and b"Classic Hoodie" in page
    assert b"Colour: Black" in page and b"Size: S" in page
    assert b"$19.99" in page
    assert b"$39.98" in page   # 2 x 19.99
    assert b"$89.97" in page   # 39.98 + 49.99


def test_header_shows_how_many_items_are_in_the_cart(client, shop):
    assert b"Cart (" not in client.get("/").data
    add(client, shop["tee"], quantity=2)
    add(client, shop["hoodie"], "Grey", "M", 1)
    assert b"Cart (3)" in client.get("/").data


# ----- Adding -----

def test_adding_goes_to_the_cart_page_with_a_message(client, shop):
    response = add(client, shop["tee"])
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/cart")
    assert b"to your cart" in client.get("/cart").data


def test_adding_the_same_item_again_adds_to_the_same_line(client, shop):
    add(client, shop["tee"], "Black", "S", 1)
    add(client, shop["tee"], "Black", "S", 1)
    assert cart_of(client) == [{"product_id": shop["tee"], "colour": "Black", "size": "S", "quantity": 2}]


def test_different_size_or_colour_is_a_different_line(client, shop):
    add(client, shop["tee"], "Black", "S")
    add(client, shop["tee"], "Black", "L")
    add(client, shop["tee"], "Red", "S")
    assert len(cart_of(client)) == 3


def test_no_size_chosen_sends_shopper_back_to_the_product(client, shop):
    response = add(client, shop["tee"], size=None)
    assert response.status_code == 302
    assert f"/product/{shop['tee']}" in response.headers["Location"]
    assert cart_of(client) == []
    page = client.get(response.headers["Location"])
    assert b"Please choose a size." in page.data


def test_sold_out_size_is_refused(client, shop):
    page = add(client, shop["tee"], "Black", "M", follow=True)  # lands back on the product page
    assert cart_of(client) == []
    assert b"Sorry, Black in size M is sold out." in page.data


def test_cannot_add_more_than_is_in_stock(client, shop):
    add(client, shop["tee"], "Black", "S", 99)  # only 3 left
    assert cart_of(client)[0]["quantity"] == 3
    assert b"most you can buy" in client.get("/cart").data


def test_stock_limit_counts_what_is_already_in_the_cart(client, shop):
    add(client, shop["hoodie"], "Grey", "M", 2)  # all 2 left
    add(client, shop["hoodie"], "Grey", "M", 1)
    assert cart_of(client)[0]["quantity"] == 2


def test_never_more_than_ten_of_one_item(client, shop):
    add(client, shop["tee"], "Black", "L", 25)  # 25 in stock
    assert cart_of(client)[0]["quantity"] == 10


@pytest.mark.parametrize("quantity", ["0", "-2", "abc", ""])
def test_bad_quantities_are_refused(client, shop, quantity):
    add(client, shop["tee"], quantity=quantity)
    assert cart_of(client) == []


def test_unknown_product_colour_or_size_is_refused(client, shop):
    add(client, 9999)
    add(client, shop["tee"], "Purple", "S")  # no purple tee
    add(client, shop["tee"], "Black", "XL")  # no XL
    add(client, "not-a-number")
    assert cart_of(client) == []


def test_add_only_works_with_post(client, shop):
    assert client.get("/cart/add").status_code == 405


# ----- Changing and removing -----

def test_update_changes_the_quantity(client, shop):
    add(client, shop["tee"], "Black", "S", 1)
    client.post("/cart/update", data={"product_id": shop["tee"], "colour": "Black", "size": "S", "quantity": 3})
    assert cart_of(client)[0]["quantity"] == 3


def test_update_cannot_go_over_stock(client, shop):
    add(client, shop["tee"], "Black", "S", 1)
    client.post("/cart/update", data={"product_id": shop["tee"], "colour": "Black", "size": "S", "quantity": 8})
    assert cart_of(client)[0]["quantity"] == 3


def test_update_to_zero_removes_the_line(client, shop):
    add(client, shop["tee"], "Black", "S", 2)
    client.post("/cart/update", data={"product_id": shop["tee"], "colour": "Black", "size": "S", "quantity": 0})
    assert cart_of(client) == []


def test_update_with_a_bad_quantity_changes_nothing(client, shop):
    add(client, shop["tee"], "Black", "S", 2)
    client.post("/cart/update", data={"product_id": shop["tee"], "colour": "Black", "size": "S", "quantity": "lots"})
    assert cart_of(client)[0]["quantity"] == 2


def test_remove_takes_out_only_that_line(client, shop):
    add(client, shop["tee"], "Black", "S")
    add(client, shop["hoodie"], "Grey", "M")
    client.post("/cart/remove", data={"product_id": shop["tee"], "colour": "Black", "size": "S"})
    assert [line["product_id"] for line in cart_of(client)] == [shop["hoodie"]]


def test_removing_something_not_in_the_cart_is_harmless(client, shop):
    add(client, shop["tee"], "Black", "S")
    response = client.post("/cart/remove", data={"product_id": shop["hoodie"], "colour": "Grey", "size": "M"},
                           follow_redirects=True)
    assert response.status_code == 200
    assert len(cart_of(client)) == 1


# ----- Staff change things after something was added -----

def test_cart_lowers_quantity_when_stock_drops(app, client, shop):
    add(client, shop["tee"], "Black", "S", 3)
    set_stock(app, shop["tee"], "Black", "S", 1)
    page = client.get("/cart").data
    assert b"Only 1 of" in page
    assert cart_of(client)[0]["quantity"] == 1


def test_cart_drops_items_that_sold_out(app, client, shop):
    add(client, shop["tee"], "Black", "S", 1)
    set_stock(app, shop["tee"], "Black", "S", 0)
    page = client.get("/cart").data
    assert b"no longer available" in page
    assert b"Your cart is empty" in page
    assert cart_of(client) == []


def test_cart_drops_items_whose_product_was_deleted(app, client, shop):
    add(client, shop["hoodie"], "Grey", "M", 1)
    with app.app_context():
        db.session.delete(db.session.get(Product, shop["hoodie"]))
        db.session.commit()
    page = client.get("/cart").data
    assert b"no longer sold" in page
    assert cart_of(client) == []


def test_cart_uses_the_current_price(app, client, shop):
    add(client, shop["tee"], "Black", "S", 1)
    with app.app_context():
        db.session.get(Product, shop["tee"]).price = 25
        db.session.commit()
    assert b"$25.00" in client.get("/cart").data


# ----- Product page -----

def test_product_page_has_a_working_add_to_cart_form(client, shop):
    page = client.get(f"/product/{shop['tee']}?colour=Red").data
    assert b'action="/cart/add"' in page
    assert b'name="colour" value="Red"' in page
    assert b'name="size" value="S"' in page
    assert b"coming in Sprint 2" not in page


def test_product_page_button_is_off_when_the_colour_is_sold_out(app, client, shop):
    set_stock(app, shop["hoodie"], "Grey", "M", 0)
    page = client.get(f"/product/{shop['hoodie']}").data
    assert b"This colour is sold out" in page


# ----- Cart and login -----

def test_cart_survives_logging_in(client, shop):
    add(client, shop["tee"], "Black", "S", 2)
    login(client, EMAIL, PASSWORD)
    assert cart_of(client)[0]["quantity"] == 2
    assert b"Spiral Tee" in client.get("/cart").data


def test_cart_is_emptied_on_logout(client, shop):
    login(client, EMAIL, PASSWORD)
    add(client, shop["tee"])
    client.post("/logout")
    assert cart_of(client) == []


def test_two_shoppers_have_separate_carts(app, client, shop):
    add(client, shop["tee"])
    other = app.test_client()
    assert b"Your cart is empty" in other.get("/cart").data
