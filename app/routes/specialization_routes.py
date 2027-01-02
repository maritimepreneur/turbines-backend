from flask_restx import Namespace, Resource, abort
from flask_jwt_extended import jwt_required, get_jwt_identity
from flask import request
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from app.database import db
from app.services.specialization_service import SpecializationService
from app.schemas.specialization_schema import SpecializationSchema
from app.utils import role_required, permission_required
from app.models.registration import (
    Registration,
    RegistrationPaymentStatus,
    RegistrationPaymentType,
    TraningCourseLevel,
)
from app.models.specialization import Specialization
from app.services.email_service import EmailService

specialization_ns = Namespace("specializations", description="Specialization Management")
specialization_svc = SpecializationService(db.session)

specialization_response_schema = SpecializationSchema.get_schema(specialization_ns)
specialization_post_schema = SpecializationSchema.post_schema(specialization_ns)
specialization_filter_schema = SpecializationSchema.filter_schema(specialization_ns)
specialization_filter_response = SpecializationSchema.filter_response_schema(specialization_ns)

@specialization_ns.route("/")
class SpecializationList(Resource):
    @jwt_required()
    @permission_required("training.view", "training.manage")
    @specialization_ns.doc(security="Bearer Auth")
    def get(self):
        """Get all specializations (Standard)"""
        return specialization_svc.get_all_specializations()
    
    @jwt_required()
    @permission_required("training.view", "training.manage")
    @specialization_ns.doc(security="Bearer Auth")
    @specialization_ns.expect(specialization_filter_schema)
    @specialization_ns.response(200, "Success", specialization_filter_response)
    def post(self):
        """Search and Filter Specializations with Pagination"""
        return specialization_svc.get_specialization_list_filter(specialization_ns.payload)

@specialization_ns.route("/create")
class SpecializationCreate(Resource):
    @jwt_required()
    @role_required("ADMIN", "HR", "OPERATION")
    @specialization_ns.doc(security="Bearer Auth")
    @specialization_ns.expect(specialization_post_schema)
    @specialization_ns.marshal_with(specialization_response_schema)
    def post(self):
        """Create a new specialization"""
        data = specialization_ns.payload or {}
        if "price" in data:
            abort(400, message="Atur harga melalui endpoint harga specialization")
        return specialization_svc.create_specialization(data)

@specialization_ns.route("/<int:id>")
class SpecializationDetail(Resource):
    @jwt_required()
    @role_required("ADMIN", "HR", "OPERATION", "USER")
    @specialization_ns.doc(security="Bearer Auth")
    @specialization_ns.marshal_with(specialization_response_schema)
    def get(self, id):
        """Get specialization detail"""
        return specialization_svc.get_specialization_by_id(id)
    
    @jwt_required()
    @role_required("ADMIN", "HR", "OPERATION")
    @specialization_ns.doc(security="Bearer Auth")
    @specialization_ns.expect(specialization_post_schema)
    @specialization_ns.marshal_with(specialization_response_schema)
    def put(self, id):
        """Update specialization detail"""
        data = specialization_ns.payload or {}
        if "price" in data:
            abort(400, message="Atur harga melalui endpoint harga specialization")
        return specialization_svc.update_specialization(id, data)
    
    @jwt_required()
    @role_required("ADMIN")
    @specialization_ns.doc(security="Bearer Auth")
    def delete(self, id):
        """Delete a specialization"""
        return specialization_svc.delete_specialization(id)


@specialization_ns.route("/<int:id>/price")
class SpecializationPrice(Resource):
    @jwt_required()
    @role_required("ADMIN", "FINANCE")
    def get(self, id):
        specialization = db.session.query(Specialization).get(id)
        if not specialization:
            return {"code": 404, "message": "Specialization tidak ditemukan"}, 404
        return {
            "code": 200,
            "message": "Harga specialization berhasil dimuat",
            "data": {"specialization_id": specialization.id, "price": float(specialization.price) if specialization.price is not None else None},
        }, 200

    @jwt_required()
    @role_required("ADMIN", "FINANCE")
    def put(self, id):
        specialization = db.session.query(Specialization).get(id)
        if not specialization:
            return {"code": 404, "message": "Specialization tidak ditemukan"}, 404

        data = request.get_json(silent=True) or {}
        raw_price = data.get("price")
        try:
            price = Decimal(str(raw_price))
        except (InvalidOperation, TypeError, ValueError):
            return {"code": 400, "message": "Harga harus berupa angka yang valid"}, 400
        if not price.is_finite() or price <= 0 or price > Decimal("999999999999.99"):
            return {"code": 400, "message": "Harga harus lebih dari 0 dan tidak melebihi 999999999999.99"}, 400
        if price.as_tuple().exponent < -2:
            return {"code": 400, "message": "Harga maksimal memiliki 2 angka desimal"}, 400

        specialization.price = price
        specialization.updated_by = int(get_jwt_identity())
        db.session.commit()
        return {
            "code": 200,
            "message": "Harga specialization berhasil disimpan",
            "data": {"specialization_id": specialization.id, "price": float(specialization.price)},
        }, 200

    @jwt_required()
    @role_required("ADMIN", "FINANCE")
    def delete(self, id):
        specialization = db.session.query(Specialization).get(id)
        if not specialization:
            return {"code": 404, "message": "Specialization tidak ditemukan"}, 404
        specialization.price = None
        specialization.updated_by = int(get_jwt_identity())
        db.session.commit()
        return {
            "code": 200,
            "message": "Harga specialization berhasil dihapus",
            "data": {"specialization_id": specialization.id, "price": None},
        }, 200


@specialization_ns.route("/register")
class SpecializationRegistration(Resource):
    @jwt_required()
    @permission_required("training.view", "training.manage", "employee.self")
    def post(self):
        data = request.get_json(silent=True) or {}
        specialization_id = data.get("specialization_id")
        participant_name = str(data.get("name") or "").strip()
        participant_email = str(data.get("email") or "").strip().lower()
        participant_phone = str(data.get("phone") or "").strip()

        specialization = db.session.query(Specialization).get(specialization_id)
        if not specialization:
            return {"code": 404, "message": "Specialization tidak ditemukan"}, 404
        if specialization.price is None or float(specialization.price) <= 0:
            return {
                "code": 409,
                "message": "Harga specialization belum ditentukan oleh Admin.",
            }, 409
        if not participant_name or not participant_email:
            return {"code": 400, "message": "Nama dan email wajib diisi"}, 400

        existing = db.session.query(Registration).filter(
            Registration.specialization_id == specialization.id,
            Registration.created_by == int(get_jwt_identity()),
        ).first()
        if existing:
            return {"code": 409, "message": "Peserta sudah terdaftar pada spesialisasi ini"}, 409

        year = date.today().year
        last_codes = [
            row.participant_code
            for row in db.session.query(Registration.participant_code)
            .filter(Registration.participant_code.like(f"SPC-{year}-%"))
            .all()
        ]
        numbers = []
        for code in last_codes:
            try:
                numbers.append(int(str(code).rsplit("-", 1)[-1]))
            except (TypeError, ValueError):
                pass
        participant_code = f"SPC-{year}-{max(numbers, default=0) + 1:04d}"

        registration = Registration(
            training_course_level=TraningCourseLevel.SPC,
            payment_type=RegistrationPaymentType.FULL,
            payment_status=RegistrationPaymentStatus.PENDING,
            payments={
                "participant_name": participant_name,
                "participant_email": participant_email,
                "participant_phone": participant_phone,
                "amount": str(specialization.price),
            },
            due_date=date.today() + timedelta(days=7),
            participant_code=participant_code,
            specialization_id=specialization.id,
            created_by=int(get_jwt_identity()),
        )
        db.session.add(registration)
        db.session.commit()
        db.session.refresh(registration)
        email_report = EmailService(db.session).send_specialization_event(
            registration,
            "SPECIALIZATION_REGISTERED",
        )
        return {
            "code": 201,
            "message": "Pendaftaran specialization berhasil dicatat",
            "data": {
                "id": registration.id,
                "participant_code": participant_code,
                "payment_status": "Pending",
                "price": float(specialization.price or 0),
                "specialization": specialization.to_dict(),
                "due_date": registration.due_date.isoformat(),
                "notification": email_report,
            },
        }, 201


@specialization_ns.route("/registrations")
class SpecializationRegistrationList(Resource):
    @jwt_required()
    @role_required("ADMIN", "FINANCE")
    def get(self):
        official_slugs = [
            "blue-business-development",
            "blue-carbon",
            "blue-community-development",
            "blue-circular-economy",
            "blue-data-intelligence",
            "blue-energy",
            "blue-farming",
            "blue-finance",
            "blue-food",
            "blue-port",
            "blue-shipping",
            "blue-tourism",
        ]
        rows = db.session.query(Registration).filter(
            Registration.specialization_id.isnot(None),
            Registration.specialization.has(Specialization.slug.in_(official_slugs)),
        ).order_by(Registration.id.desc()).all()
        return {
            "code": 200,
            "message": "Success",
            "data": [
                {
                    "id": row.id,
                    "participant_code": row.participant_code,
                    "payment_status": row.payment_status.value if row.payment_status else None,
                    "due_date": row.due_date.isoformat() if row.due_date else None,
                    "specialization": row.specialization.to_dict() if row.specialization else None,
                    "payments": row.payments or {},
                    "created_at": row.created_at.isoformat() if row.created_at else None,
                }
                for row in rows
            ],
        }, 200


@specialization_ns.route("/registrations/<int:registration_id>/pay")
class SpecializationRegistrationPay(Resource):
    @jwt_required()
    @role_required("ADMIN", "FINANCE")
    def post(self, registration_id):
        registration = db.session.query(Registration).get(registration_id)
        if not registration:
            return {"code": 404, "message": "Pendaftaran tidak ditemukan"}, 404
        was_paid = registration.payment_status == RegistrationPaymentStatus.PAID
        registration.payment_status = RegistrationPaymentStatus.PAID
        registration.updated_by = int(get_jwt_identity())
        db.session.commit()
        db.session.refresh(registration)
        email_report = None
        if not was_paid:
            email_report = EmailService(db.session).send_specialization_event(
                registration,
                "SPECIALIZATION_PAID",
            )
        return {
            "code": 200,
            "message": "Pembayaran specialization diverifikasi lunas",
            "data": {
                "id": registration.id,
                "participant_code": registration.participant_code,
                "payment_status": "Paid",
                "notification": email_report,
            },
        }, 200