from sqlalchemy import Table, Column, BigInteger, ForeignKey
from app.infra.db.database import Base

product_tag_table_name = "product_tags"

product_tags_table = Table(
    product_tag_table_name,
    Base.metadata,
    Column("product_id", BigInteger, ForeignKey(
        "products.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", BigInteger, ForeignKey(
        "tags.id", ondelete="CASCADE"), primary_key=True)
)
