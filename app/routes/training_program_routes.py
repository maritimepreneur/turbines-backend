from datetime import date
from flask import abort
from flask_jwt_extended import get_jwt_identity
from flask_restx import Namespace, Resource, fields

from app.database import db
from app.models.training_program import TrainingProgram
from app.utils import role_required


training_program_ns = Namespace(
    "training-programs",
    description="Training Program Tracks Management",
)


def _normalize_str_list(value):
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _normalize_timeline(value):
    if not isinstance(value, list):
        return []
    result = []
    for item in value:
        if not isinstance(item, dict):
            continue
        label = str(item.get("label") or "").strip()
        date_text = str(item.get("date") or "").strip()
        if label:
            result.append({"label": label, "date": date_text})
    return result


def _parse_date(value):
    if not value:
        return None
    if isinstance(value, date):
        return value
    raw = str(value).strip()
    if not raw:
        return None
    return date.fromisoformat(raw[:10])


def _serialize_error_if_invalid_dates(start_dt, end_dt):
    if start_dt and end_dt and end_dt < start_dt:
        abort(400, "Tanggal akhir tidak boleh lebih awal dari tanggal mulai.")


timeline_item_model = training_program_ns.model(
    "TrainingProgramTimelineItem",
    {
        "label": fields.String(required=True),
        "date": fields.String(required=True),
    },
)

program_payload_model = training_program_ns.model(
    "TrainingProgramPayload",
    {
        "name": fields.String(required=False),
        "level": fields.String(required=False),
        "duration": fields.String(required=False),
        "seats": fields.Integer(required=False),
        "icon_key": fields.String(required=False),
        "badge_color": fields.String(required=False),
        "description": fields.String(required=False),
        "highlights": fields.List(fields.String, required=False),
        "summary": fields.String(required=False),
        "batch_label": fields.String(required=False),
        "start_date": fields.String(required=False),
        "end_date": fields.String(required=False),
        "reference_url": fields.String(required=False),
        "benefits": fields.List(fields.String, required=False),
        "eligibility": fields.List(fields.String, required=False),
        "modules": fields.List(fields.String, required=False),
        "selection_timeline": fields.List(fields.Nested(timeline_item_model), required=False),
        "training_timeline": fields.List(fields.Nested(timeline_item_model), required=False),
        "is_active": fields.Boolean(required=False),
        "program_category": fields.String(required=False, enum=["FOUNDATION", "SPECIALIZATION"]),
        "is_scholarship": fields.Boolean(required=False),
        "acronym_title": fields.String(required=False),
        "slug": fields.String(required=False),
        "price": fields.Float(required=False),
    },
)


@training_program_ns.route("/")
class TrainingProgramList(Resource):
    @training_program_ns.doc(security="Bearer Auth")
    @role_required("ADMIN", "HR", "OPERATION", "SCHOLARSHIP_APPLICANT")
    def get(self):
        """Get all training program tracks"""
        rows = db.session.query(TrainingProgram).order_by(TrainingProgram.id.asc()).all()
        return {
            "message": "Success",
            "code": 200,
            "status": "success",
            "data": [row.to_dict() for row in rows],
        }, 200


@training_program_ns.route("/create")
class TrainingProgramCreate(Resource):
    @training_program_ns.doc(security="Bearer Auth")
    @training_program_ns.expect(program_payload_model)
    @role_required("ADMIN", "HR", "OPERATION")
    def post(self):
        """Create a new training program track"""
        data = training_program_ns.payload or {}
        name = str(data.get("name") or "").strip()
        if not name:
            abort(400, "Nama program wajib diisi.")

        seats = int(data.get("seats") or 0)
        if seats < 0:
            abort(400, "Kuota kursi tidak boleh negatif.")

        start_dt = _parse_date(data.get("start_date"))
        end_dt = _parse_date(data.get("end_date"))
        _serialize_error_if_invalid_dates(start_dt, end_dt)

        row = TrainingProgram(
            name=name,
            level=(data.get("level") or "").strip() or None,
            duration=(data.get("duration") or "").strip() or None,
            seats=seats,
            icon_key=(data.get("icon_key") or "graduation").strip() or "graduation",
            badge_color=(data.get("badge_color") or "emerald").strip() or "emerald",
            description=(data.get("description") or "").strip() or None,
            highlights=_normalize_str_list(data.get("highlights")),
            summary=(data.get("summary") or "").strip() or None,
            batch_label=(data.get("batch_label") or "").strip() or None,
            start_date=start_dt,
            end_date=end_dt,
            reference_url=(data.get("reference_url") or "").strip() or None,
            benefits=_normalize_str_list(data.get("benefits")),
            eligibility=_normalize_str_list(data.get("eligibility")),
            modules=_normalize_str_list(data.get("modules")),
            selection_timeline=_normalize_timeline(data.get("selection_timeline")),
            training_timeline=_normalize_timeline(data.get("training_timeline")),
            is_active=bool(data.get("is_active", True)),
            program_category=(data.get("program_category") or "").strip().upper() or None,
            is_scholarship=bool(data.get("is_scholarship", False)),
            acronym_title=(data.get("acronym_title") or "").strip() or None,
            slug=(data.get("slug") or "").strip() or None,
            price=data.get("price") if data.get("price") is not None else None,
            created_by=get_jwt_identity(),
        )
        db.session.add(row)
        db.session.commit()
        return {
            "message": "Training program created successfully",
            "code": 201,
            "status": "success",
            "data": row.to_dict(),
        }, 201


@training_program_ns.route("/update/<int:id>")
class TrainingProgramUpdate(Resource):
    @training_program_ns.doc(security="Bearer Auth")
    @training_program_ns.expect(program_payload_model)
    @role_required("ADMIN", "HR", "OPERATION")
    def put(self, id):
        """Update a training program track"""
        row = db.session.query(TrainingProgram).get(id)
        if not row:
            abort(404, f"Training program ID {id} not found")

        data = training_program_ns.payload or {}

        if "name" in data:
            name = str(data.get("name") or "").strip()
            if not name:
                abort(400, "Nama program wajib diisi.")
            row.name = name

        if "seats" in data and data.get("seats") is not None:
            seats = int(data["seats"])
            if seats < 0:
                abort(400, "Kuota kursi tidak boleh negatif.")
            row.seats = seats

        for text_key in ("level", "duration", "description", "summary", "batch_label", "reference_url"):
            if text_key in data:
                setattr(row, text_key, (data.get(text_key) or "").strip() or None)

        for key in ("icon_key", "badge_color"):
            if key in data and data.get(key):
                setattr(row, key, str(data[key]).strip())

        for list_key in ("highlights", "benefits", "eligibility", "modules"):
            if list_key in data:
                setattr(row, list_key, _normalize_str_list(data.get(list_key)))

        for tl_key in ("selection_timeline", "training_timeline"):
            if tl_key in data:
                setattr(row, tl_key, _normalize_timeline(data.get(tl_key)))

        new_start = _parse_date(data.get("start_date")) if "start_date" in data else row.start_date
        new_end = _parse_date(data.get("end_date")) if "end_date" in data else row.end_date
        _serialize_error_if_invalid_dates(new_start, new_end)
        row.start_date = new_start
        row.end_date = new_end

        if "is_active" in data:
            row.is_active = bool(data.get("is_active"))
        for key in ("program_category", "acronym_title", "slug"):
            if key in data:
                setattr(row, key, (data.get(key) or "").strip() or None)
        if "is_scholarship" in data:
            row.is_scholarship = bool(data.get("is_scholarship"))
        if "price" in data:
            row.price = data.get("price")

        row.updated_by = get_jwt_identity()
        db.session.commit()
        db.session.refresh(row)

        return {
            "message": "Training program updated successfully",
            "code": 200,
            "status": "success",
            "data": row.to_dict(),
        }, 200


@training_program_ns.route("/<int:id>")
class TrainingProgramDelete(Resource):
    @training_program_ns.doc(security="Bearer Auth")
    @role_required("ADMIN", "HR", "OPERATION")
    def delete(self, id):
        """Delete a training program track"""
        row = db.session.query(TrainingProgram).get(id)
        if not row:
            abort(404, f"Training program ID {id} not found")

        db.session.delete(row)
        db.session.commit()
        return {
            "message": "Training program deleted successfully",
            "code": 200,
            "status": "success",
        }, 200
