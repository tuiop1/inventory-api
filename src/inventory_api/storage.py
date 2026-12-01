
from dataclasses import dataclass, field

from flask import current_app


@dataclass
class ProductStore:
    products: dict[int, dict] = field(default_factory=dict)
    next_id = 1



def get_store() -> ProductStore:
    return current_app.extensions["product_store"]