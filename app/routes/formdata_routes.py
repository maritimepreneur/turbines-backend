from flask import request, send_file
from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import jwt_required
from io import BytesIO
from app.database import db
from app.services.formdata_service import FormDataService, MAX_CV_SIZE_BYTES
from app.schemas.formdata_schema import FormDataSchema
from app.utils import response, role_required

formdata_ns = Namespace("formdata", description="Form Data Management")

formdata_svc = FormDataService(db.session)

formdata_response_schema = FormDataSchema.get_schema(formdata_ns)
formdata_post_schema = FormDataSchema.post_schema(formdata_ns)
formdata_filter_schema = FormDataSchema.filter_schema(formdata_ns)
formdata_filter_response = FormDataSchema.filter_response_schema(formdata_ns)
formdata_update_schema = FormDataSchema.post_schema(formdata_ns) 
formdata_pipeline_status_schema = FormDataSchema.pipeline_status_schema(formdata_ns)
interview_schedule_schema = formdata_ns.model("InterviewScheduleRequest", {
    "interview_datetime": fields.DateTime(required=True),
    "interviewer_name": fields.String(required=True, min_length=1),
})
notification_channel_schema = formdata_ns.model("NotificationChannelResult", {
    "status": fields.String(enum=[
        "sent",
        "not_configured",
        "not_opted_in",
        "no_recipient",
        "invalid_recipient",
        "failed",
    ])
})
notification_report_schema = formdata_ns.model("ApplicantNotificationReport", {
    "email": fields.Nested(notification_channel_schema),
    "whatsapp": fields.Nested(notification_channel_schema),
})
formdata_update_response_schema = formdata_ns.inherit(
    "FormDataUpdateResponse",
    formdata_response_schema,
    {"notifications": fields.Nested(notification_report_schema)},
)
notification_preferences_schema = FormDataSchema.notification_preferences_schema(formdata_ns)

@formdata_ns.route("/")
class FormDataList(Resource):

    @jwt_required()
    @role_required("ADMIN", "FINANCE", "BIZDEV", "HR", "OPERATION")
    @formdata_ns.doc(security="Bearer Auth")
    @formdata_ns.response(200, "Success", formdata_response_schema)
    def get(self):
        """Get all formdata (simple list)"""
        return formdata_svc.get_all_formdata()

    @jwt_required()
    @role_required("ADMIN", "FINANCE", "BIZDEV")
    @formdata_ns.doc(security="Bearer Auth")
    @formdata_ns.expect(formdata_filter_schema)
    @formdata_ns.response(200, "Success", formdata_filter_response)
    def post(self):
        """Search and filter formdata with pagination"""
        return formdata_svc.get_formdata_list_filter(formdata_ns.payload)


@formdata_ns.route("/my")
class MyFormDataList(Resource):

    @jwt_required()
    @role_required("SCHOLARSHIP_APPLICANT")
    @formdata_ns.doc(security="Bearer Auth")
    def get(self):
        """Get scholarship applications created by the current applicant."""
        return formdata_svc.get_my_formdata()


@formdata_ns.route("/my/notification-preferences")
class MyFormDataNotificationPreferences(Resource):

    @jwt_required()
    @role_required("SCHOLARSHIP_APPLICANT")
    @formdata_ns.doc(security="Bearer Auth")
    @formdata_ns.expect(notification_preferences_schema, validate=True)
    def patch(self):
        """Update the applicant's consent for WhatsApp interview updates."""
        payload = formdata_ns.payload or {}
        return formdata_svc.update_my_whatsapp_notification_preference(
            payload.get("whatsapp_notifications_opt_in")
        )


@formdata_ns.route("/create")
class FormDataCreate(Resource):

    @jwt_required()
    @role_required("ADMIN", "FINANCE", "BIZDEV", "HR", "OPERATION", "SCHOLARSHIP_APPLICANT")
    @formdata_ns.doc(security="Bearer Auth")
    @formdata_ns.expect(formdata_post_schema)
    @formdata_ns.marshal_with(formdata_response_schema)
    def post(self):
        """Create new formdata"""
        if request.mimetype == "multipart/form-data":
            if (
                request.content_length is not None
                and request.content_length > MAX_CV_SIZE_BYTES + 1024 * 1024
            ):
                return response(413, "Ukuran CV maksimal 10 MB.")
            payload = request.form.to_dict()
            cv_file = request.files.get("cv_file")
            return formdata_svc.create_formdata(payload, cv_file=cv_file)
        return formdata_svc.create_formdata(formdata_ns.payload)


@formdata_ns.route("/<int:id>/cv")
class FormDataCV(Resource):
    @jwt_required()
    @role_required("ADMIN", "HR")
    @formdata_ns.doc(security="Bearer Auth")
    def get(self, id):
        """Preview an applicant CV PDF."""
        cv_file = formdata_svc.get_cv_file(id)
        if not cv_file:
            return {"message": "CV not found."}, 404

        file_data, filename = cv_file
        response = send_file(
            BytesIO(file_data),
            mimetype="application/pdf",
            as_attachment=False,
            download_name=filename,
            max_age=0,
        )
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response


@formdata_ns.route("/<int:id>")
class FormDataDetail(Resource):

    @jwt_required()
    @role_required("ADMIN", "FINANCE", "BIZDEV")
    @formdata_ns.doc(security="Bearer Auth")
    @formdata_ns.marshal_with(formdata_response_schema)
    def get(self, id):
        """Get formdata detail"""
        return formdata_svc.get_formdata_by_id(id)

    @jwt_required()
    @role_required("ADMIN", "FINANCE")
    @formdata_ns.doc(security="Bearer Auth")
    @formdata_ns.expect(formdata_post_schema) 
    @formdata_ns.marshal_with(formdata_update_response_schema)
    def put(self, id):
        """Update selection status or interview"""
        return formdata_svc.update_selection(id, formdata_ns.payload)

    @jwt_required()
    @role_required("ADMIN", "HR", "OPERATION")
    @formdata_ns.doc(security="Bearer Auth")
    def delete(self, id):
        """Delete formdata"""
        return formdata_svc.delete_formdata(id)


@formdata_ns.route("/<int:id>/pipeline-status")
class FormDataPipelineStatus(Resource):

    @jwt_required()
    @role_required("ADMIN", "FINANCE", "BIZDEV", "HR", "OPERATION")
    @formdata_ns.doc(security="Bearer Auth")
    @formdata_ns.expect(formdata_pipeline_status_schema)
    @formdata_ns.marshal_with(formdata_update_response_schema)
    def patch(self, id):
        """Update an applicant's dashboard pipeline status"""
        payload = formdata_ns.payload or {}
        return formdata_svc.update_pipeline_status(id, payload.get("status"))


@formdata_ns.route("/<int:id>/interview-schedule")
class FormDataInterviewSchedule(Resource):

    @jwt_required()
    @role_required("ADMIN")
    @formdata_ns.doc(security="Bearer Auth")
    @formdata_ns.expect(interview_schedule_schema, validate=True)
    @formdata_ns.marshal_with(formdata_update_response_schema)
    def put(self, id):
        """Set a required interviewer and date before shortlisting an applicant."""
        return formdata_svc.schedule_interview(id, formdata_ns.payload or {})