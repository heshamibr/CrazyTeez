# FILE UNUSED: nothing imports this file anymore. It checked the input for the old JSON admin
# routes, which were replaced by the HTML staff pages in routes/admin.py (ADM-01, ADM-03).
from pydantic import BaseModel, Field, ConfigDict, field_validator
from decimal import Decimal

class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    sku: str=Field(min_length=1, max_length=64)
    name: str=Field(min_length=5, max_length=30)
    description: str | None = None
    price: Decimal=Field(ge=0, max_digits=10, decimal_places=2)
    stock: int = Field(default=0, ge=0)

class ProductUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    sku: str = Field(default=None, min_length=1, max_length=64)
    name: str = Field(default=None, min_length=1, max_length=30)
    description: str | None = None
    stock: int = Field(default=None, ge=0)

class StockAdjust(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)

    quantity: int = Field(ge=-1_000_000, le=1_000_000)
    note: str | None = Field(default=None, max_length=200)

    @field_validator("quantity")
    @classmethod
    def not_zero(cls, v):
        if v == 0:
            raise ValueError("quantity cannot be zero")
        return v

class StockSet(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)

    quantity: int = Field(ge=0, le=1_000_000)