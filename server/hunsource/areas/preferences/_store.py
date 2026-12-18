from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from hunsource.core.db import Table


class PreferencesRow(Table):
    __tablename__ = "preferences"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    value: Mapped[str]  # JSON
