from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import connect
from app.models import Category, Item
from app.schemas import ItemCreate

if __name__ == "__main__":
    with Session(connect(Settings())) as db:
        category = db.scalar(select(Category).filter_by(slug="sensores"))
        if not category:
            raise SystemExit("Ejecutá primero python -m scripts.seed")
        example = ItemCreate(
            name="Sensor ficticio de demostración",
            category_id=category.id,
            tracking_type="stock",
            quantity=4,
        )
        db.add(Item(**example.model_dump()))
        db.commit()
