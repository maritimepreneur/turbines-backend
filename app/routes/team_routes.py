from flask_jwt_extended import jwt_required
from flask_restx import Namespace, Resource

from app.database import db
from app.schemas.team_schema import team_request_schema, team_response_schema
from app.services.team_service import TeamService
from app.utils import role_required


teams_ns = Namespace("teams", description="Operation Team Management")
team_service = TeamService(db.session)
team_request = team_request_schema(teams_ns)
team_response = team_response_schema(teams_ns)


@teams_ns.route("/")
class TeamList(Resource):
    @jwt_required()
    @role_required("ADMIN", "OPERATION")
    @teams_ns.doc(security="Bearer Auth")
    def get(self):
        return team_service.get_all_teams()


@teams_ns.route("/options")
class TeamOptions(Resource):
    @jwt_required()
    @role_required("ADMIN", "OPERATION")
    @teams_ns.doc(security="Bearer Auth")
    def get(self):
        return team_service.get_options()


@teams_ns.route("/create")
class TeamCreate(Resource):
    @jwt_required()
    @role_required("ADMIN", "OPERATION")
    @teams_ns.doc(security="Bearer Auth")
    @teams_ns.expect(team_request)
    @teams_ns.response(201, "Team created", team_response)
    def post(self):
        return team_service.create_team(teams_ns.payload)


@teams_ns.route("/<int:team_id>")
class TeamDetail(Resource):
    @jwt_required()
    @role_required("ADMIN", "OPERATION")
    @teams_ns.doc(security="Bearer Auth")
    @teams_ns.expect(team_request)
    @teams_ns.response(200, "Team updated", team_response)
    def put(self, team_id):
        return team_service.update_team(team_id, teams_ns.payload)

    @jwt_required()
    @role_required("ADMIN", "OPERATION")
    @teams_ns.doc(security="Bearer Auth")
    def delete(self, team_id):
        return team_service.delete_team(team_id)
