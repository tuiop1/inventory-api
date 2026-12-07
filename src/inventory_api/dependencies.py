from inventory_api.extensions import db
from inventory_api.repositories.category import CategoryRepository
from inventory_api.repositories.product import ProductRepository
from inventory_api.repositories.stock_movement import StockMovementRepository
from inventory_api.services.category import CategoryService
from inventory_api.services.inventory import InventoryService
from inventory_api.services.product import ProductService


def get_product_service() -> ProductService:
    session = db.session()

    return ProductService(
        session=session,
        product_repository=ProductRepository(session),
        category_repository=CategoryRepository(session),
    )


def get_category_service() -> CategoryService:
    session = db.session()

    return CategoryService(
        session=session,
        category_repository=CategoryRepository(session),
    )


def get_inventory_service() -> InventoryService:
    session = db.session()

    return InventoryService(session, StockMovementRepository(session), ProductRepository(session))
