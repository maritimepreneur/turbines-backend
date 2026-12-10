from flask_restx import fields


def team_request_schema(namespace):
    team_member = namespace.model("TeamMemberInput", {
        "employee_id": fields.Integer(allow_null=True),
        "employee_name": fields.String(required=True),
        "role_title": fields.String(required=True),
    })
    return namespace.model("TeamRequest", {
        "name": fields.String(required=True),
        "division": fields.String(required=True),
        "status": fields.String(required=True, enum=["Active", "Deployed", "Standby"]),
        "project_id": fields.Integer(allow_null=True),
        "team_lead_employee_id": fields.Integer(allow_null=True),
        "team_lead_name": fields.String(required=True),
        "members": fields.List(fields.Nested(team_member), required=True),
    })


def team_response_schema(namespace):
    member = namespace.model("TeamMember", {
        "id": fields.Integer,
        "employee_id": fields.Integer(allow_null=True),
        "employee_name": fields.String,
        "employee_nickname": fields.String,
        "employee_code": fields.String,
        "role_title": fields.String,
    })
    team = namespace.model("Team", {
        "id": fields.Integer,
        "code": fields.String,
        "name": fields.String,
        "division": fields.String,
        "status": fields.String,
        "project_id": fields.Integer,
        "project_name": fields.String,
        "team_lead_employee_id": fields.Integer(allow_null=True),
        "team_lead_name": fields.String,
        "member_count": fields.Integer,
        "members": fields.List(fields.Nested(member)),
    })
    return namespace.model("TeamResponse", {
        "message": fields.String,
        "code": fields.Integer,
        "data": fields.Nested(team),
    })
