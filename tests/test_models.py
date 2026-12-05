from inventory_api.extensions import db
from inventory_api.models import Category, Product


def test_product_persistence(app, db_tables):
    with app.app_context():
        product = Product(name="Laptop", stock=10)  # pyright: ignore[reportCallIssue]

        db.session.add(product)
        db.session.commit()

        product_id = product.id

        db.session.remove()

        stored = db.session.get(Product, product_id)

        assert stored is not None
        assert stored.name == "Laptop"
        assert stored.stock == 10


def test_product_category(app, db_tables):
    with app.app_context():
        category = Category(name="Electronics")  # pyright: ignore[reportCallIssue]
        product = Product(name="Laptop", stock=10)  # pyright: ignore[reportCallIssue]
        product.category = category

        db.session.add(product)
        db.session.commit()
        product_id = product.id
        db.session.remove()

        stored = db.session.get(Product, product_id)
        assert stored is not None
        stored_category = stored.category
        assert stored_category is not None
        assert stored_category.name == "Electronics"
        assert stored_category.products == [stored]


def test_product_update(app, db_tables):
    with app.app_context():
        product = Product(name="Laptop", stock=10)  # pyright: ignore[reportCallIssue]
        db.session.add(product)
        db.session.commit()
        product_id = product.id

        product.stock = 25
        db.session.commit()
        db.session.remove()

        stored = db.session.get(Product, product_id)
        assert stored is not None
        assert stored.stock == 25


def test_rollback(app, db_tables):
    with app.app_context():
        product = Product(name="Laptop", stock=10)  # pyright: ignore[reportCallIssue]
        db.session.add(product)
        db.session.flush()
        product_id = product.id
        assert product_id is not None

        db.session.rollback()

        assert db.session.get(Product, product_id) is None
