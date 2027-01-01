from enum import Enum
from sqlalchemy import Column, Integer, String, DateTime, UniqueConstraint, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import db
from werkzeug.security import generate_password_hash, check_password_hash

class UserRole(Enum):
    ADMIN = "ADMIN"
    USER = "USER"
    SCHOLARSHIP_APPLICANT = "SCHOLARSHIP_APPLICANT"
    EMPLOYEE = "EMPLOYEE"
    BIZDEV = "BIZDEV"
    FINANCE = "FINANCE"
    OPERATION = "OPERATION"
    HR = "HR"

class UserApprovalStatus(Enum):
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    REJECTED = "REJECTED"

class User(db.Model):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)

    username = Column(String, nullable=False)
    email = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(
        SQLEnum(UserRole, name="user_role_enum"),
        default=UserRole.USER,
        nullable=False
    )
    approval_status = Column(
        SQLEnum(UserApprovalStatus, name="user_approval_status_enum"),
        default=UserApprovalStatus.ACTIVE,
        nullable=False,
    )
    custom_role_id = Column(
        Integer,
        ForeignKey("custom_roles.id"),
        nullable=True,
    )
    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint("username", name="uq_user_username"),
        UniqueConstraint("email", name="uq_user_email"),
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    employee = relationship("Employee", back_populates="user", uselist=False)
    custom_role = relationship("CustomRole", back_populates="users")

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role.value if self.role else None,
            "approval_status": self.approval_status.value if self.approval_status else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }