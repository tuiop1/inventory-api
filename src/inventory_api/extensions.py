from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

__all__ = ["db"]


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
