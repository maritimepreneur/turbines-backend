from datetime import datetime
from uuid import uuid4

from sqlalchemy import asc
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.employees import Employee
from app.models.projects import Project
from app.models.teams import Team, TeamMember
from app.services.base_service import BaseService
from app.utils import response


TEAM_STATUSES = ("Active", "Deployed", "Standby")


class TeamService(BaseService):
    def __init__(self, db: Session):
        super().__init__(db, Team)

    def get_all_teams(self):
        try:
            teams = self.db.query(Team).order_by(Team.id.desc()).all()
            return response(200, "Success", [team.to_dict() for team in teams])
        except SQLAlchemyError as error:
            return response(500, f"Unable to load teams: {error}")

    def delete_team(self, team_id):
        team = self._get_by_id(team_id)
        if not team:
            return response(404, "Team not found")

        team_code = team.code
        try:
            self.db.delete(team)
            self.db.commit()
            return response(200, "Team deleted successfully", {
                "id": team_id,
                "code": team_code,
            })
        except SQLAlchemyError as error:
            self.db.rollback()
            return response(500, f"Unable to delete team: {error}")

    def get_options(self):
        projects = [
            {"id": project.id, "name": project.name}
            for project in self.db.query(Project).order_by(asc(Project.name)).all()
        ]
        return response(200, "Success", {
            "projects": projects,
            "statuses": list(TEAM_STATUSES),
        })

    def _validate_payload(self, data):
        name = (data.get("name") or "").strip()
        division = (data.get("division") or "").strip()
        status = data.get("status", "Active")
        project_id = data.get("project_id")
        lead_id = data.get("team_lead_employee_id")
        lead_name = (data.get("team_lead_name") or "").strip()
        members = data.get("members")

        if not name or not division:
            return response(400, "Team name and division are required"), None
        if status not in TEAM_STATUSES:
            return response(400, "Invalid team status"), None
        if project_id and not self.db.get(Project, project_id):
            return response(404, "Invalid project_id"), None
        if not isinstance(members, list) or not members:
            return response(400, "Add at least one team member"), None

        prepared_members = []
        member_names = set()
        for member in members:
            employee_id = member.get("employee_id")
            employee_name = (member.get("employee_name") or "").strip()
            role_title = (member.get("role_title") or "").strip()
            employee = None
            if employee_id:
                employee = self.db.get(Employee, employee_id)
                if not employee:
                    return response(404, f"Employee {employee_id} not found"), None
                employee_name = employee_name or employee.full_name or employee.nickname
            if not employee_name or not role_title:
                return response(400, "Each team member needs a name and role"), None
            normalized_name = employee_name.casefold()
            if normalized_name in member_names:
                return response(400, "A name cannot be added twice to one team"), None
            member_names.add(normalized_name)
            prepared_members.append({
                "employee_id": employee_id,
                "employee_name": employee_name,
                "role_title": role_title,
            })

        if not lead_name and lead_id:
            lead_employee = self.db.get(Employee, lead_id)
            if lead_employee:
                lead_name = lead_employee.full_name or lead_employee.nickname
        if not lead_name or lead_name.casefold() not in member_names:
            return response(400, "The team lead must be one of the named team members"), None

        lead_member = next(
            member for member in prepared_members
            if member["employee_name"].casefold() == lead_name.casefold()
        )

        return None, {
            "name": name,
            "division": division,
            "status": status,
            "project_id": project_id or None,
            "team_lead_employee_id": lead_member["employee_id"],
            "team_lead_name": lead_member["employee_name"],
            "members": prepared_members,
        }

    def create_team(self, data):
        error, validated = self._validate_payload(data)
        if error:
            return error

        team = Team(
            code=f"TM-PENDING-{uuid4().hex}",
            name=validated["name"],
            division=validated["division"],
            status=validated["status"],
            project_id=validated["project_id"],
            team_lead_employee_id=validated["team_lead_employee_id"],
            team_lead_name=validated["team_lead_name"],
            created_by=self.get_user_id_login(),
            updated_by=self.get_user_id_login(),
        )

        try:
            self.db.add(team)
            self.db.flush()
            team.code = f"TM-{datetime.now().year}-{team.id:03d}"
            team.members = [
                TeamMember(
                    employee_id=member["employee_id"],
                    employee_name=member["employee_name"],
                    role_title=member["role_title"],
                )
                for member in validated["members"]
            ]
            self.db.commit()
            self.db.refresh(team)
            return response(201, "Team created successfully", team.to_dict())
        except SQLAlchemyError as error:
            self.db.rollback()
            return response(500, f"Unable to create team: {error}")

    def update_team(self, team_id, data):
        team = self._get_by_id(team_id)
        if not team:
            return response(404, "Team not found")

        error, validated = self._validate_payload(data)
        if error:
            return error

        try:
            team.name = validated["name"]
            team.division = validated["division"]
            team.status = validated["status"]
            team.project_id = validated["project_id"]
            team.team_lead_employee_id = validated["team_lead_employee_id"]
            team.team_lead_name = validated["team_lead_name"]
            team.updated_by = self.get_user_id_login()

            team.members = []
            self.db.flush()
            team.members = [
                TeamMember(**member_data)
                for member_data in validated["members"]
            ]

            self.db.commit()
            self.db.refresh(team)
            return response(200, "Team updated successfully", team.to_dict())
        except SQLAlchemyError as error:
            self.db.rollback()
            return response(500, f"Unable to update team: {error}")
