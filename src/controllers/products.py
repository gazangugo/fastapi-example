import json
import os
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

router = APIRouter(prefix="/products", tags=["products"])

# --- Работа с JSON файлом ---
DATA_DIR = "data"
DATA_FILE = os.path.join(DATA_DIR, "products.json")

def ensure_data_dir():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)

def read_products() -> List[dict]:
    ensure_data_dir()
    if not os.path.exists(DATA_FILE):
        initial = [
            {"id": 1, "name": "Молоко 3.2%", "count": 10, "price": 102},
            {"id": 2, "name": "Молоко 2.5%", "count": 13, "price": 91},
            {"id": 3, "name": "Сыр Сливочный 35%", "count": 43, "price": 298},
            {"id": 4, "name": "Сыр плавленный с грибами", "count": 10, "price": 165},
            {"id": 5, "name": "Сыр чечил", "count": 12, "price": 100},
            {"id": 6, "name": "Сметана 10%", "count": 30, "price": 120},
            {"id": 7, "name": "Сметана 20%", "count": 2, "price": 150}
        ]
        write_products(initial)
        return initial
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def write_products(products: List[dict]):
    ensure_data_dir()
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=2)

# --- Модели Pydantic ---
class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    count: int = Field(..., ge=0)
    price: int = Field(..., ge=0)

class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    count: Optional[int] = Field(None, ge=0)
    price: Optional[int] = Field(None, ge=0)

class ProductResponse(BaseModel):
    id: int
    name: str
    count: int
    price: int

def get_next_id(products: List[dict]) -> int:
    return max(p["id"] for p in products) + 1 if products else 1

# --- Эндпоинты ---
@router.get("/", response_model=dict)
async def get_products(sorting: Optional[str] = Query(None, regex="^(asc|desc)$")):
    products = read_products()
    if sorting:
        reverse = (sorting == "desc")
        products.sort(key=lambda x: x["name"].lower(), reverse=reverse)
    return {
        "products": products,
        "total": len(products)
    }

@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int):
    products = read_products()
    for p in products:
        if p["id"] == product_id:
            return p
    raise HTTPException(status_code=404, detail="Product not found")

@router.post("/", response_model=ProductResponse, status_code=201)
async def create_product(product: ProductCreate):
    products = read_products()
    new_id = get_next_id(products)
    new_product = {
        "id": new_id,
        "name": product.name,
        "count": product.count,
        "price": product.price
    }
    products.append(new_product)
    write_products(products)
    return new_product

@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(product_id: int, product_data: ProductUpdate):
    products = read_products()
    for idx, p in enumerate(products):
        if p["id"] == product_id:
            if product_data.name is not None:
                p["name"] = product_data.name
            if product_data.count is not None:
                p["count"] = product_data.count
            if product_data.price is not None:
                p["price"] = product_data.price
            write_products(products)
            return p
    raise HTTPException(status_code=404, detail="Product not found")

@router.delete("/{product_id}", status_code=204)
async def delete_product(product_id: int):
    products = read_products()
    for idx, p in enumerate(products):
        if p["id"] == product_id:
            products.pop(idx)
            write_products(products)
            return
    raise HTTPException(status_code=404, detail="Product not found")