class ApplicationError(Exception):
    pass


class ProductNotFoundError(ApplicationError):
    def __init__(self):
        super().__init__("Product not found")


class CategoryNotFoundError(ApplicationError):
    def __init__(self):
        super().__init__("Product not found")


class CategoryAlreadyExistsError(ApplicationError):
    def __init__(self):
        super().__init__("Category already exists")


class InsufficientStockError(ApplicationError):
    pass


class StockLimitExceededError(ApplicationError):
    pass


class IdempotencyConflictError(ApplicationError):
    pass
