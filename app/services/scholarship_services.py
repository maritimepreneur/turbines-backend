from sqlalchemy import desc, asc, or_
from flask_jwt_extended import get_jwt_identity
from datetime import datetime
from flask import abort

from app.models.scholarship import Scholarship, ScholarshipStatus
from app.models.training_program import TrainingProgram
from app.models.users import User


class ScholarshipService:

    CATEGORY_MAPPING = {
        "individual": "Individual Member",
        "corporate": "Corporate Member",
        "student": "Student Member",
        "retired": "Retired Member"
    }

    CATEGORY_CODE_PREFIX = {
        "individual": "IND",
        "corporate": "CORP",
        "student": "STU",
        "retired": "RET"
    }

    TYPE_MAPPING = {
        "partial_a": "Partial Funded A",
        "partial_b": "Partial Funded B",
        "fully": "Fully Funded"
    }

    def __init__(self, db_session):
        self.db = db_session

    def generate_code(self, category):

        if category not in self.CATEGORY_MAPPING:
            raise ValueError("Invalid scholarship category")

        category_code = self.CATEGORY_CODE_PREFIX.get(category.lower(), "GEN")
        
        today = datetime.now().strftime("%y%m%d")
        prefix = f"SCH-{category_code}-{today}-"

        last_scholarship = (
            self.db.query(Scholarship)
            .filter(Scholarship.code.ilike(f"{prefix}%"))
            .order_by(desc(Scholarship.code))
            .first()
        )

        if not last_scholarship:
            increment = 1
        else:
            last_number = last_scholarship.code.split("-")[-1]
            increment = int(last_number) + 1

        return f"{prefix}{increment:05d}"

    def calculate_price(self, original_price, discount):

        return original_price - (original_price * discount / 100)

    def _normalize_string_list(self, value):
        if value is None:
            return []
        if not isinstance(value, list):
            return []
        return [str(item).strip() for item in value if str(item).strip()]

    def _ensure_batch_program_card(self, scholarship, current_user_id):
        label = (scholarship.batch_label or "").strip()
        if not label or label.lower() == "batch 19":
            return

        existing = (
            self.db.query(TrainingProgram)
            .filter(
                or_(
                    TrainingProgram.name.ilike(label),
                    TrainingProgram.batch_label.ilike(label),
                )
            )
            .first()
        )
        if existing:
            return

        program = TrainingProgram(
            name=label,
            level="Batch Baru",
            duration=None,
            seats=scholarship.quota if scholarship.quota is not None else 0,
            icon_key="sparkles",
            badge_color="indigo",
            description=f"Program beasiswa {label} — {scholarship.name}.",
            highlights=[
                f"{scholarship.name} ({scholarship.type})",
                "Terbuka untuk pendaftaran online",
            ],
            summary=f"Program {label} yang dikelola oleh Admin melalui Skema Beasiswa dan Jalur Program.",
            batch_label=label,
            start_date=scholarship.date,
            end_date=scholarship.end_date,
            reference_url=scholarship.reference_url,
            benefits=self._normalize_string_list(scholarship.benefits),
            eligibility=self._normalize_string_list(scholarship.eligibility),
            modules=[],
            selection_timeline=[],
            training_timeline=[],
            is_active=True,
            created_by=current_user_id,
        )
        self.db.add(program)

    def create(self, data):
        current_user_id = get_jwt_identity()
        
        raw_type = data.get("type", "").lower()
        formatted_type = self.TYPE_MAPPING.get(raw_type, "Partial Funded A")
        
        raw_category = data.get("category", "").lower()
        formatted_category = self.CATEGORY_MAPPING.get(raw_category, "Individual Member")

        code = self.generate_code(raw_category)
        
        price = self.calculate_price(
            data.get("original_price", 0),
            data.get("discount", 0)
        )

        raw_quota = data.get("quota")
        quota = int(raw_quota) if raw_quota is not None else 0
        if quota < 0:
            abort(400, "Quota cannot be negative")

        new_scholarship = Scholarship(
            name=data.get("name"),
            status=ScholarshipStatus.ACTIVE, 
            date=data.get("date"),
            end_date=data.get("end_date") or None,
            batch_label=(data.get("batch_label") or "").strip() or None,
            
            type=formatted_type, 
            category=formatted_category,
            
            original_price=data.get("original_price"),
            discount=data.get("discount"),
            price=price,
            code=code,
            quota=quota,
            benefits=self._normalize_string_list(data.get("benefits")),
            eligibility=self._normalize_string_list(data.get("eligibility")),
            reference_url=(data.get("reference_url") or "").strip() or None,
            created_by=current_user_id
        )

        self.db.add(new_scholarship)
        self._ensure_batch_program_card(new_scholarship, current_user_id)
        self.db.commit()

        return {
            "message": "Scholarship created successfully",
            "code": 201,
            "status": "success",
            "data": new_scholarship.to_dict()
        }

    def update(self, scholarship_id, data):
        scholarship = self.db.query(Scholarship).get(scholarship_id)
        if not scholarship:
            abort(404, f"Scholarship ID {scholarship_id} not found")

        current_user_id = get_jwt_identity()

        for key, value in data.items():
            if hasattr(scholarship, key):
                if key == "status" and value:
                    try:
                        value = ScholarshipStatus[value.upper()]
                    except KeyError:
                        continue
                
                elif key == "type" and value:
                    value = self.TYPE_MAPPING.get(value.lower(), value)
                
                elif key == "category" and value:
                    value = self.CATEGORY_MAPPING.get(value.lower(), value)

                elif key == "quota":
                    if value is None:
                        continue
                    value = int(value)
                    if value < 0:
                        abort(400, "Quota cannot be negative")

                elif key in ("benefits", "eligibility"):
                    value = self._normalize_string_list(value)

                elif key == "reference_url":
                    value = (value or "").strip() or None

                elif key == "batch_label":
                    value = (value or "").strip() or None

                elif key == "end_date":
                    value = value or None

                setattr(scholarship, key, value)

        scholarship.price = self.calculate_price(
            scholarship.original_price,
            scholarship.discount
        )

        scholarship.updated_by = current_user_id
        self._ensure_batch_program_card(scholarship, current_user_id)
        self.db.commit()
        
        self.db.refresh(scholarship)

        return {
            "message": "Scholarship updated successfully",
            "code": 200,
            "status": "success",
            "data": scholarship.to_dict()
        }
    
    def get_all_simple(self):
        """ Get all Scholarship (Simple List) """
        return self.db.query(Scholarship).all()

    def get_all(self, payload):

        page_size = payload.get("page_size", 25)
        page_number = payload.get("page_number", 1)
        search = payload.get("search", "")
        status = payload.get("status")
        category = payload.get("category")
        scholarship_type = payload.get("type")
        min_price = payload.get("min_price")
        max_price = payload.get("max_price")
        sort_by = payload.get("sort_by", "id")
        sort_order = payload.get("sort_order", "DESC")

        query = self.db.query(Scholarship)

        if search:
            query = query.filter(
                or_(
                    Scholarship.name.ilike(f"%{search}%"),
                    Scholarship.code.ilike(f"%{search}%"),
                    Scholarship.type.ilike(f"%{search}%"),
                    Scholarship.category.ilike(f"%{search}%"),
                )
            )

        if status:
            query = query.filter(Scholarship.status == status)

        if category:
            query = query.filter(Scholarship.category.ilike(f"%{category}%"))

        if scholarship_type:
            query = query.filter(Scholarship.type.ilike(f"%{scholarship_type}%"))

        if min_price is not None:
            query = query.filter(Scholarship.price >= min_price)

        if max_price is not None:
            query = query.filter(Scholarship.price <= max_price)

        sort_column = getattr(Scholarship, sort_by) if hasattr(Scholarship, sort_by) else Scholarship.id

        if sort_order.upper() == "DESC":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

        total_items = query.count()
        total_pages = (total_items + page_size - 1) // page_size
        offset = (page_number - 1) * page_size

        scholarships = query.offset(offset).limit(page_size).all()

        return {
            "message": "Success",
            "code": 200,
            "status": "success",
            "data": {
                "list": [s.to_dict() for s in scholarships],
                "pagination": {
                    "current_page": page_number,
                    "page_size": page_size,
                    "total_pages": total_pages,
                    "total_items": total_items
                }
            }
        }

    def get_by_id(self, scholarship_id):

        scholarship = self.db.query(Scholarship).get(scholarship_id)

        if not scholarship:
            abort(404, f"Scholarship ID {scholarship_id} not found")

        return {
            "message": "Success",
            "code": 200,
            "status": "success",
            "data": scholarship.to_dict()
        }

    def delete(self, scholarship_id):

        scholarship = self.db.query(Scholarship).get(scholarship_id)

        if not scholarship:
            abort(404, f"Scholarship ID {scholarship_id} not found")

        self.db.delete(scholarship)
        self.db.commit()

        return {
            "message": "Scholarship deleted successfully",
            "code": 200,
            "status": "success"
        }