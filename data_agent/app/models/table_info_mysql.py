from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from data_agent.app.models.base import Base


class TableInfoMySQL(Base):
    """持久层ORM模型跟MySQL进行交互操作（CURD）"""

    __tablename__ = "table_info"
    id: Mapped[str] = mapped_column(String(64), primary_key=True, comment="表编号")
    name: Mapped[str | None] = mapped_column(String(128), comment="表名称")
    role: Mapped[str | None] = mapped_column(String(32), comment="表类型（fact/dim）")
    description: Mapped[str | None] = mapped_column(Text, comment="表描述")
