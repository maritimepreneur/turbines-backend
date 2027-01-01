from sqlalchemy import Boolean, Column, Date, Integer, JSON, Numeric, String, Text

from app.database import db
from app.models.meta.meta import Meta


class TrainingProgram(db.Model, Meta):
    __tablename__ = "training_programs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    level = Column(String, nullable=True)
    duration = Column(String, nullable=True)
    seats = Column(Integer, nullable=False, default=0)
    icon_key = Column(String, nullable=False, default="graduation")
    badge_color = Column(String, nullable=False, default="emerald")
    description = Column(Text, nullable=True)
    highlights = Column(JSON, nullable=True)
    summary = Column(Text, nullable=True)
    batch_label = Column(String, nullable=True)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    reference_url = Column(String, nullable=True)
    benefits = Column(JSON, nullable=True)
    eligibility = Column(JSON, nullable=True)
    modules = Column(JSON, nullable=True)
    selection_timeline = Column(JSON, nullable=True)
    training_timeline = Column(JSON, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    program_category = Column(String, nullable=True)
    is_scholarship = Column(Boolean, nullable=False, default=False)
    acronym_title = Column(String, nullable=True)
    slug = Column(String, nullable=True, unique=True)
    price = Column(Numeric(14, 2), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "level": self.level,
            "duration": self.duration,
            "seats": self.seats if self.seats is not None else 0,
            "icon_key": self.icon_key or "graduation",
            "badge_color": self.badge_color or "emerald",
            "description": self.description,
            "highlights": self.highlights if self.highlights is not None else [],
            "summary": self.summary,
            "batch_label": self.batch_label,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "reference_url": self.reference_url,
            "benefits": self.benefits if self.benefits is not None else [],
            "eligibility": self.eligibility if self.eligibility is not None else [],
            "modules": self.modules if self.modules is not None else [],
            "selection_timeline": self.selection_timeline if self.selection_timeline is not None else [],
            "training_timeline": self.training_timeline if self.training_timeline is not None else [],
            "is_active": bool(self.is_active),
            "program_category": self.program_category,
            "is_scholarship": bool(self.is_scholarship),
            "acronym_title": self.acronym_title,
            "slug": self.slug,
            "price": float(self.price) if self.price is not None else 0,
        }
