from app.database import db
from sqlalchemy import Boolean, Column, Integer, Numeric, String
from sqlalchemy.orm import relationship
from app.models.meta.meta import Meta

class Specialization(db.Model, Meta):
    __tablename__ = "specialization"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    code = Column(String, nullable=False)
    program_category = Column(String, nullable=False, default="SPECIALIZATION")
    is_scholarship = Column(Boolean, nullable=False, default=False)
    acronym_title = Column(String, nullable=True)
    slug = Column(String, nullable=True, unique=True)
    price = Column(Numeric(14, 2), nullable=True)

    registration = relationship("Registration", back_populates="specialization")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "code": self.code,
            "program_category": self.program_category,
            "is_scholarship": bool(self.is_scholarship),
            "acronym_title": self.acronym_title,
            "slug": self.slug,
            "price": float(self.price) if self.price is not None else None,
            "meta": {
                "created_at": self.created_at.isoformat() if self.created_at else None,
                "updated_at": self.updated_at.isoformat() if self.updated_at else None,
                "created_by": self.created_by,
                "updated_by": self.updated_by
            }
        }