from flask_jwt_extended import jwt_required
from flask_restx import Namespace, Resource

from app.database import db
from app.services.training_batch_service import TrainingBatchService
from app.utils import role_required


training_batch_ns = Namespace("training-batches", description="Training Course Batches")
service = TrainingBatchService(db.session)


@training_batch_ns.route("/")
class TrainingBatchList(Resource):
    @jwt_required()
    @role_required("ADMIN", "HR", "OPERATION", "SCHOLARSHIP_APPLICANT")
    @training_batch_ns.doc(security="Bearer Auth")
    def get(self):
        return service.get_all()


@training_batch_ns.route("/create")
class TrainingBatchCreate(Resource):
    @jwt_required()
    @role_required("ADMIN", "HR", "OPERATION")
    @training_batch_ns.doc(security="Bearer Auth")
    def post(self):
        return service.create_next()


@training_batch_ns.route("/<int:batch_id>")
class TrainingBatchDelete(Resource):
    @jwt_required()
    @role_required("ADMIN", "HR", "OPERATION")
    @training_batch_ns.doc(security="Bearer Auth")
    def delete(self, batch_id):
        return service.delete(batch_id)
