from flask import Blueprint, jsonify, request, abort, session
from pydantic import BaseModel
from schemas import ProductCreate, StockAdjust, ProductUpdate, StockSet
from models import Product
from db import db
from sqlalchemy import select, update
from auth import current_user

def parse_json(schema: type[BaseModel]):
    return schema.model_validate(request.get_json(silent=True))


bp = Blueprint("admin", __name__)
@bp.before_request
def require_staff():
    user = current_user()        
    if not user:
        abort(401, description="Login required")
    if user.get("role") != "ADMIN":
        abort(403, description="Admin access required")

@bp.get("/product/<int:product_id>")
def get_product_(product_id: int):
    product = db.get_or_404(Product, product_id)
    return jsonify(product.to_dict()), 200


@bp.post("/product")
def create_product():
    data = parse_json(ProductCreate)
    product = Product(**data.model_dump())
    db.session.add(product)
    db.session.commit()
    return jsonify(product.to_dict()), 201

@bp.put("/product/<int:product_id>")
def update_product(product_id: int):
    data = parse_json(ProductUpdate)
    product = db.get_or_404(Product, product_id)

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)

    db.session.commit()
    return jsonify(product.to_dict), 200

@bp.delete("/product/<int:product_id>")
def delete_product(product_id: int):
    product = db.get_or_404(Product, product_id)
    db.session.delete(product)
    return "", 204

@bp.get("/product/<int:product_id>/stock")
def get_product_stock(product_id: int):
    product = db.get_or_404(Product, product_id)
    return {
        "name":product.name,
        "stock":product.stock
    }, 200

@bp.post("/product/<int:product_id>/adjust")
def adjust_product_stock(product_id:int):
    data = parse_json(StockAdjust)

    row = db.session.execute(
        update(Product)
        .where(Product.id == product_id, Product.stock + data.quantity >= 0)
        .values(stock=Product.stock + data.quantity)
        .returning(Product.stock)
    ).first()

    if row is None:
        current = db.session.scalar(select(Product.stock).where(Product.id == product_id))
        if current is None:
            abort(404, description="Product not found")
        abort(409, description=f"Insufficient stock: {current} available")

    db.session.commit()

    new_stock = row.stock
    return jsonify(
        id=product_id,
        previous_stock=new_stock - data.quantity,
        change=data.quantity,
        stock=new_stock,
    ), 200

@bp.put("/product/<int:product_id>/stock")
def set_product_stock(product_id:int):
    data = parse_json(StockSet)
    product = db.get_or_404(Product, product_id)

    previous = product.stock
    product.stock = data.stock
    db.session.commit()

    return jsonify(
        id=product.id,
        name=product.name,
        previous_stock=previous,
        stock=product.stock,
    ), 200