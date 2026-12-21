from sqlalchemy import Boolean, Column, Integer, UniqueConstraint

from app.database import db
from app.models.meta.meta import Meta


class TrainingBatch(db.Model, Meta):
    __tablename__ = "training_batches"
    __table_args__ = (
        UniqueConstraint("batch_number", name="uq_training_batch_number"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_number = Column(Integer, nullable=False)
    is_active = Column(Boolean, nullable=False, default=False)

    def to_dict(self):
        return {
            "id": self.id,
            "batch_number": self.batch_number,
            "is_active": self.is_active,
        }
