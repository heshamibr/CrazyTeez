"""UI-02 Product Search."""
import pytest

from conftest import CUSTOMER
from db import db
from models import Product, ProductStock


@pytest.fixture
def shop(app):
    with app.app_context():
        for sku, name, category, price, description in [
            ("T1", "Spiral Tee", "T-Shirts", 19.99, "Cotton tee with a spiral print"),
            ("H1", "Classic Hoodie", "Hoodies", 49.99, "Heavy fleece hoodie"),
            ("H2", "Zip Hoodie", "Hoodies", 59.99, "Lightweight zip-up"),
            ("P1", "Cargo Pants", "Pants", 39.99, "Many pockets"),
        ]:
            product = Product(sku=sku, name=name, category=category, price=price, description=description, images=[])
            db.session.add(product)
            db.session.flush()
            db.session.add(ProductStock(product_id=product.id, colour="Black", size="M", quantity=5))
        db.session.commit()


def names_on(client, url):
    page = client.get(url).get_data(as_text=True)
    return [n for n in ("Spiral Tee", "Classic Hoodie", "Zip Hoodie", "Cargo Pants")
            if f'<span class="product-name">{n}</span>' in page]


def test_search_by_name(client, shop):
    assert names_on(client, "/?q=spiral") == ["Spiral Tee"]


def test_search_ignores_case(client, shop):
    assert names_on(client, "/?q=CARGO") == ["Cargo Pants"]


def test_search_by_category(client, shop):
    assert names_on(client, "/?q=hoodies") == ["Classic Hoodie", "Zip Hoodie"]


def test_search_by_description(client, shop):
    assert names_on(client, "/?q=fleece") == ["Classic Hoodie"]


def test_every_word_must_match_in_any_order(client, shop):
    assert names_on(client, "/?q=hoodie zip") == ["Zip Hoodie"]
    assert names_on(client, "/?q=hoodie spiral") == []


def test_blank_search_shows_everything(client, shop):
    assert len(names_on(client, "/?q=")) == 4
    assert len(names_on(client, "/?q=%20%20")) == 4


def test_no_match_says_so(client, shop):
    page = client.get("/?q=zzzz").get_data(as_text=True)
    assert "No products match" in page


def test_search_combines_with_filters(client, shop):
    assert names_on(client, "/?q=hoodie&max_price=50") == ["Classic Hoodie"]


def test_search_inside_a_category(client, shop):
    assert names_on(client, "/category/hoodies?q=zip") == ["Zip Hoodie"]


def test_search_box_keeps_the_typed_words_and_heading(client, shop):
    page = client.get("/?q=zip").get_data(as_text=True)
    assert 'value="zip"' in page and "Results for" in page


def test_filters_keep_the_search_words(client, shop):
    page = client.get("/?q=zip").get_data(as_text=True)
    assert '<input type="hidden" name="q" value="zip">' in page


def test_html_in_search_is_escaped(client, shop):
    page = client.get("/?q=%3Cscript%3Ealert(1)%3C/script%3E").get_data(as_text=True)
    assert "<script>alert(1)" not in page


def test_search_by_colour(client, shop):
    # every product in the fixture comes in Black
    assert names_on(client, "/?q=black%20hoodie") == ["Classic Hoodie", "Zip Hoodie"]


def test_words_match_from_the_start_of_a_word(client, shop):
    assert names_on(client, "/?q=hood") == ["Classic Hoodie", "Zip Hoodie"]   # "hood" -> hoodie
    assert names_on(client, "/?q=oodie") == []                               # not the middle of a word


def test_name_matches_come_first(client, shop):
    with client.application.app_context():
        extra = Product(sku="A1", name="Beanie", category="Accessories", price=9.99,
                        description="Warm like a hoodie", images=[])
        db.session.add(extra)
        db.session.flush()
        db.session.add(ProductStock(product_id=extra.id, colour="Black", size="One Size", quantity=5))
        db.session.commit()
    page = client.get("/?q=hoodie").get_data(as_text=True)
    assert page.index("Classic Hoodie") < page.index("Beanie")
