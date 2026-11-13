# FILE UNUSED: nothing imports this file anymore. The store pages now read products from the
# database (see products.py). These 12 samples were not loaded into the database.
"""Sample products, used until the real products table in the database is ready.

The pages only rely on these keys, so the database version must return the same shape:
    id, name, category, price, description
    images: list of {"url", "alt"}   (url is inside static/, alt is for screen readers)
    stock:  {colour: {size: how many are left}}   e.g. {"Black": {"S": 3, "M": 0}}

The photo files don't exist yet (adding photos is ADM-01), so the pages show
static/no-photo.svg instead until real photos are added.
"""

SAMPLE_PRODUCTS = [
    {
        "id": 1,
        "name": "Graphic Tee – Spiral Pattern",
        "category": "T-Shirts",
        "price": 19.99,
        "description": "Regular fit, 100% cotton, with a screen-printed spiral pattern on the front.",
        "images": [{"url": "images/spiral-tee.jpg", "alt": "Black t-shirt with a white spiral print on the front"}],
        "stock": {
            "Black": {"S": 3, "M": 10, "L": 8, "XL": 2},
            "Red": {"S": 5, "M": 0, "L": 4, "XL": 0},
            "Purple": {"S": 0, "M": 6, "L": 1, "XL": 3},
        },
    },
    {
        "id": 2,
        "name": "Retro Sunset Tee",
        "category": "T-Shirts",
        "price": 22.99,
        "description": "Relaxed fit tee with a faded retro sunset graphic. 100% cotton, pre-shrunk.",
        "images": [{"url": "images/sunset-tee.jpg", "alt": "Cream t-shirt with an orange and yellow sunset print"}],
        "stock": {
            "Cream": {"S": 6, "M": 9, "L": 0, "XL": 4},
            "Navy": {"S": 2, "M": 0, "L": 5, "XL": 7},
        },
    },
    {
        "id": 3,
        "name": "Classic Logo Tee",
        "category": "T-Shirts",
        "price": 17.99,
        "description": "Everyday crew-neck tee with a small CrazyTeez logo on the chest. Soft cotton blend.",
        "images": [{"url": "images/logo-tee.jpg", "alt": "White t-shirt with a small CrazyTeez logo on the chest"}],
        "stock": {
            "White": {"S": 12, "M": 15, "L": 9, "XL": 6},
            "Black": {"S": 8, "M": 0, "L": 11, "XL": 5},
            "Grey": {"S": 0, "M": 4, "L": 4, "XL": 0},
        },
    },
    {
        "id": 4,
        "name": "Wave Pullover Hoodie",
        "category": "Hoodies",
        "price": 44.99,
        "description": "Midweight fleece hoodie with a wave print, front pocket and drawstring hood.",
        "images": [{"url": "images/wave-hoodie.jpg", "alt": "Grey hoodie with black wavy lines across the chest"}],
        "stock": {
            "Grey": {"S": 4, "M": 7, "L": 6, "XL": 3},
            "Black": {"S": 0, "M": 5, "L": 2, "XL": 1},
        },
    },
    {
        "id": 5,
        "name": "Checker Zip-Up Hoodie",
        "category": "Hoodies",
        "price": 49.99,
        "description": "Full-zip hoodie with a checkerboard band across the chest. Brushed fleece inside.",
        "images": [{"url": "images/checker-hoodie.jpg", "alt": "Navy zip-up hoodie with a white checkerboard band across the chest"}],
        "stock": {
            "Navy": {"S": 3, "M": 0, "L": 6, "XL": 2},
            "Black": {"S": 5, "M": 4, "L": 0, "XL": 3},
        },
    },
    {
        "id": 6,
        "name": "Smiley Oversized Hoodie",
        "category": "Hoodies",
        "price": 46.99,
        "description": "Oversized fit with dropped shoulders and a smiley face print on the chest.",
        "images": [{"url": "images/smiley-hoodie.jpg", "alt": "Green hoodie with a white smiley face on the chest"}],
        "stock": {
            "Green": {"S": 2, "M": 6, "L": 6, "XL": 0},
            "Cream": {"S": 4, "M": 3, "L": 0, "XL": 2},
        },
    },
    {
        "id": 7,
        "name": "Relaxed Cargo Pants",
        "category": "Pants",
        "price": 39.99,
        "description": "Relaxed-fit cotton twill cargo pants with two snap side pockets.",
        "images": [{"url": "images/cargo-pants.jpg", "alt": "Olive cargo pants with a pocket on each leg"}],
        "stock": {
            "Olive": {"S": 3, "M": 8, "L": 5, "XL": 2},
            "Black": {"S": 0, "M": 6, "L": 4, "XL": 0},
        },
    },
    {
        "id": 8,
        "name": "Classic Sweatpants",
        "category": "Pants",
        "price": 34.99,
        "description": "Fleece sweatpants with an elastic waist, drawstring and cuffed ankles.",
        "images": [{"url": "images/sweatpants.jpg", "alt": "Grey sweatpants with a drawstring waist and cuffed ankles"}],
        "stock": {
            "Grey": {"S": 6, "M": 10, "L": 7, "XL": 4},
            "Black": {"S": 4, "M": 0, "L": 3, "XL": 3},
        },
    },
    {
        "id": 9,
        "name": "Straight-Leg Jeans",
        "category": "Pants",
        "price": 49.99,
        "description": "Straight-leg jeans in a mid-wash denim with classic five-pocket styling.",
        "images": [{"url": "images/jeans.jpg", "alt": "Blue straight-leg jeans"}],
        "stock": {
            "Blue": {"S": 2, "M": 5, "L": 0, "XL": 3},
        },
    },
    {
        "id": 10,
        "name": "Logo Beanie",
        "category": "Accessories",
        "price": 14.99,
        "description": "Ribbed knit beanie with a woven CrazyTeez patch. One size fits most.",
        "images": [{"url": "images/beanie.jpg", "alt": "Black knit beanie with an orange CrazyTeez patch"}],
        "stock": {
            "Black": {"One Size": 14},
            "Orange": {"One Size": 0},
        },
    },
    {
        "id": 11,
        "name": "Canvas Tote Bag",
        "category": "Accessories",
        "price": 12.99,
        "description": "Heavy canvas tote with a printed CrazyTeez logo. Fits a 15-inch laptop.",
        "images": [{"url": "images/tote.jpg", "alt": "Natural canvas tote bag with the CrazyTeez logo"}],
        "stock": {
            "Natural": {"One Size": 20},
        },
    },
    {
        "id": 12,
        "name": "Dad Cap",
        "category": "Accessories",
        "price": 16.99,
        "description": "Washed cotton cap with an embroidered logo and an adjustable strap.",
        "images": [{"url": "images/cap.jpg", "alt": "Navy cap with a white CrazyTeez logo on the front"}],
        "stock": {
            "Navy": {"One Size": 9},
            "White": {"One Size": 5},
        },
    },
]
