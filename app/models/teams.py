from sqlalchemy import Column, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import db
from app.models.meta.meta import Meta


class Team(db.Model, Meta):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String, nullable=False)
    name = Column(String, nullable=False)
    division = Column(String, nullable=False)
    status = Column(String, nullable=False, default="Active")
    project_id = Column(
        Integer,
        ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True,
    )
    team_lead_employee_id = Column(
        Integer,
        ForeignKey("employees.id", ondelete="SET NULL"),
        nullable=True,
    )
    team_lead_name = Column(String, nullable=True)

    project = relationship("Project", foreign_keys=[project_id])
    team_lead = relationship("Employee", foreign_keys=[team_lead_employee_id])
    members = relationship(
        "TeamMember",
        back_populates="team",
        cascade="all, delete-orphan",
        order_by="TeamMember.id",
    )

    __table_args__ = (
        UniqueConstraint("code", name="uq_team_code"),
    )

    def to_dict(self):
        lead_name = self.team_lead_name
        if not lead_name and self.team_lead:
            lead_name = self.team_lead.full_name or self.team_lead.nickname

        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "division": self.division,
            "status": self.status,
            "project_id": self.project_id,
            "project_name": self.project.name if self.project else None,
            "team_lead_employee_id": self.team_lead_employee_id,
            "team_lead_name": lead_name,
            "members": [member.to_dict() for member in self.members],
            "member_count": len(self.members),
            "meta": {
                "created_at": self.created_at.isoformat() if self.created_at else None,
                "updated_at": self.updated_at.isoformat() if self.updated_at else None,
                "created_by": self.created_by,
                "updated_by": self.updated_by,
            },
        }


class TeamMember(db.Model):
    __tablename__ = "team_members"

    id = Column(Integer, primary_key=True, autoincrement=True)
    team_id = Column(
        Integer,
        ForeignKey("teams.id", ondelete="CASCADE"),
        nullable=False,
    )
    employee_id = Column(
        Integer,
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=True,
    )
    employee_name = Column(String, nullable=True)
    role_title = Column(String, nullable=False)

    team = relationship("Team", back_populates="members")
    employee = relationship("Employee")

    __table_args__ = (
        UniqueConstraint("team_id", "employee_id", name="uq_team_member_employee"),
    )

    def to_dict(self):
        employee_nickname = None
        employee_code = None
        employee_name = self.employee_name
        if self.employee:
            employee_name = (
                employee_name or self.employee.full_name or self.employee.nickname
            )
            employee_nickname = self.employee.nickname
            employee_code = self.employee.employee_code

        return {
            "id": self.id,
            "employee_id": self.employee_id,
            "employee_name": employee_name,
            "employee_nickname": employee_nickname,
            "employee_code": employee_code,
            "role_title": self.role_title,
        }
