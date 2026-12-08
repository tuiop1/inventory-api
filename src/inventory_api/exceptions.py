class ApplicationError(Exception):
    pass


class ResourceNotFoundError(ApplicationError):
    pass


class ConflictError(ApplicationError):
    pass


class ProductNotFoundError(ResourceNotFoundError):
    def __init__(self):
        super().__init__("Product not found")


class CategoryNotFoundError(ResourceNotFoundError):
    def __init__(self):
        super().__init__("Category not found")


class CategoryAlreadyExistsError(ConflictError):
    def __init__(self):
        super().__init__("Category already exists")


class ProductHasMovementsError(ConflictError):
    def __init__(self):
        super().__init__("Product has stock movements and cannot be deleted")


class InsufficientStockError(ConflictError):
    pass


class StockLimitExceededError(ConflictError):
    pass


class IdempotencyConflictError(ConflictError):
    pass
