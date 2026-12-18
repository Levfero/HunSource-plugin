from sqlalchemy.orm import Mapped, mapped_column

from hunsource.core.db import Table


class UserRow(Table):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    api_key: Mapped[str] = mapped_column(unique=True)
