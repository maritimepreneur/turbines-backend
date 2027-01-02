import traceback
from sqlalchemy.orm import Session
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from flask_jwt_extended import create_access_token, create_refresh_token
from datetime import datetime, timedelta
from flask import current_app
from typing import Optional, Dict, Any

from app.models.employees import Employee
from app.models.users import User, UserRole, UserApprovalStatus
from app.models.employees import EmployeeGender, Religion, BloodType, MaritalStatus, EmployeeStatus
from datetime import date
from app.services.base_service import BaseService
from app.services.email_service import EmailService
from app.utils import response, effective_permissions

class AuthService(BaseService):
    def __init__(self, db: Session):
        super().__init__(db, User)

    def _register_employee(self, data: Dict[str, Any]):
        username = str(data.get("username") or "").strip()
        email = str(data.get("email") or "").strip().lower()
        password = data.get("password")
        confirm_password = data.get("confirm_password")
        full_name = str(data.get("full_name") or "").strip()
        handphone = str(data.get("handphone") or "").strip()
        gender = str(data.get("gender") or "").strip().upper()
        division = str(data.get("division") or "").strip()
        role = str(data.get("role") or "").strip()

        if not all([username, full_name, email, handphone, gender, division, role, password, confirm_password]):
            return response(400, "Required employee fields are missing")
        if password != confirm_password:
            return response(400, "Password and Confirm Password do not match")
        if len(password) < 8:
            return response(400, "Password must be at least 8 characters")
        if gender not in EmployeeGender.__members__:
            return response(400, "Gender must be MALE or FEMALE")

        existing_user = self.db.query(User).filter(
            (func.lower(User.email) == email) | (func.lower(User.username) == username.lower())
        ).first()
        if existing_user:
            return response(409, "Username or Email already registered")

        try:
            birth_date = None
            birth_date_value = data.get("birth_date")
            if isinstance(birth_date_value, str) and birth_date_value.strip():
                birth_date = datetime.strptime(birth_date_value.strip(), "%Y-%m-%d").date()

            user = User(
                username=username,
                email=email,
                role=UserRole.EMPLOYEE,
                approval_status=UserApprovalStatus.PENDING,
            )
            user.set_password(password)
            self.db.add(user)
            self.db.flush()

            employee_code = f"EMP-SELF-{user.id}"
            religion = str(data.get("religion") or "").strip().upper() or None
            blood_type = str(data.get("blood_type") or "").strip().upper() or None
            marital_status = str(data.get("marital_status") or "").strip().upper() or None

            if religion and religion not in Religion.__members__:
                return response(400, "Invalid religion")
            if blood_type and blood_type not in BloodType.__members__:
                return response(400, "Invalid blood type")
            if marital_status and marital_status not in MaritalStatus.__members__:
                return response(400, "Invalid marital status")

            employee = Employee(
                full_name=full_name,
                nickname=str(data.get("nickname") or "").strip() or f"{full_name.split()[0]}-{user.id}",
                residence_address=str(data.get("residence_address") or "").strip() or None,
                permanent_address=str(data.get("permanent_address") or "").strip() or None,
                birth_place=str(data.get("birth_place") or "").strip() or None,
                birth_date=birth_date,
                gender=EmployeeGender[gender],
                religion=Religion[religion] if religion else None,
                blood_type=BloodType[blood_type] if blood_type else None,
                nationality=str(data.get("nationality") or "Indonesia").strip() or None,
                marital_status=MaritalStatus[marital_status] if marital_status else None,
                ktp=str(data.get("ktp") or "").strip() or None,
                driving_license=str(data.get("driving_license") or "").strip() or None,
                npwp=str(data.get("npwp") or "").strip() or None,
                phone=None,
                whatsapp=None,
                email=email,
                handphone=handphone,
                employee_code=employee_code,
                img_url="",
                signature_img_url="",
                signature_scale=1.0,
                division=division,
                role=role,
                employment_status=EmployeeStatus.ACTIVE,
                user_id=user.id,
            )
            self.db.add(employee)
            self.db.commit()
            self.db.refresh(user)
            return response(
                201,
                "Employee registration submitted and waiting for Admin approval",
                self._serialize_user(user),
            )
        except IntegrityError:
            self.db.rollback()
            return response(409, "Username or Email already registered")
        except Exception as error:
            self.db.rollback()
            current_app.logger.exception("Failed to self-register employee")
            return response(500, "Could not submit employee registration")
    
    def register_user(self, data: Dict[str, Any]):

        try:
            username = data.get('username')
            email = data.get('email')
            password = data.get('password')
            confirm_password = data.get('confirm_password')
            requested_role = data.get('role')
            if requested_role is not None and not isinstance(requested_role, str):
                return response(400, "Public registration is only available for scholarship applicants")
            role_name = (requested_role or 'SCHOLARSHIP_APPLICANT').upper()

            if not all([username, email, password, confirm_password]):
                return response(400, "All fields (Username, Email, Password, Confirm Password) are required")

            if password != confirm_password:
                return response(400, "Password and Confirm Password do not match")

            account_type = (data.get("account_type") or role_name).upper()
            if account_type == "EMPLOYEE" or role_name == "EMPLOYEE":
                return self._register_employee(data)
            if role_name != "SCHOLARSHIP_APPLICANT":
                return response(403, "Employee accounts must be created by Human Resources")

            existing_user = self.db.query(User).filter(
                (User.email == email) | (User.username == username)
            ).first()
            
            if existing_user:
                return response(409, "Username or Email already registered")

            try:
                role_enum = UserRole[role_name]
            except KeyError:
                return response(400, f"Role {role_name} is not valid")

            new_user = User(
                username=username,
                email=email,
                role=role_enum,
                approval_status=UserApprovalStatus.ACTIVE,
            )
            new_user.set_password(password)

            self.db.add(new_user)
            self.db.commit()
            self.db.refresh(new_user)

            return response(201, "User registered successfully", self._serialize_user(new_user))

        except IntegrityError:
            self.db.rollback()
            return response(400, "Data integrity error (Possible duplicate username/email)")
        except Exception as e:
            self.db.rollback()
            return response(500, str(e))
    
    def login_user(self, data: Dict[str, Any]):

        try:
            identifier = data.get('identifier')
            password = data.get('password')
            
            if not isinstance(identifier, str) or not identifier.strip() or not password:
                return response(400, "Identifier and password are required")
            identifier = identifier.strip()
            
            user = self._authenticate_user(identifier, password)
            
            if not user:
                return response(401, "Invalid credentials")

            if user.approval_status == UserApprovalStatus.PENDING:
                return response(403, "Akun Anda sedang menunggu persetujuan Admin")
            if user.approval_status == UserApprovalStatus.REJECTED:
                return response(403, "Pendaftaran akun karyawan Anda ditolak")

            if user.role == UserRole.EMPLOYEE:
                employee = self.db.query(Employee).filter(
                    Employee.user_id == user.id
                ).first()
                if not employee:
                    return response(403, "Employee account has not been provisioned by Human Resources")
            
            additional_claims = {
                "role": user.role.value if hasattr(user.role, "value") else user.role,
                "username": user.username,
                "permissions": effective_permissions(user),
            }
            
            access_token = create_access_token(
                identity=str(user.id),
                additional_claims=additional_claims,
                expires_delta=timedelta(hours=1)
            )
            
            refresh_token = create_refresh_token(
                identity=str(user.id),
                additional_claims=additional_claims,
                expires_delta=timedelta(days=30)
            )
            
            return response(200, "Login successful", {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "user": self._serialize_user(user)
            })
            
        except Exception as e:
            return response(500, str(e))
        
    def update_password(self, user_id: int, data: Dict[str, Any]):

        try:
            current_password = data.get("current_password")
            new_password = data.get("new_password")
            confirm_password = data.get("confirm_password")

            if not all([current_password, new_password, confirm_password]):
                return response(400, "All fields are required")

            if new_password != confirm_password:
                return response(400, "New password and confirm password do not match")
            
            if len(new_password) < 8:
                return response(400, "New password must be at least 8 characters long")

            user = self.db.query(User).get(user_id)

            if not user:
                return response(404, "User not found")

            if not user.check_password(current_password):
                return response(401, "Current password is incorrect")
            
            user.set_password(new_password)

            self.db.commit()

            return response(200, "Password updated successfully")

        except Exception as e:
            self.db.rollback()
            return response(500, str(e))
    
    def refresh_token(self, user_id: str, claims: Dict[str, Any]):
        """ Refresh access token """
        try:
            user = self.db.query(User).get(int(user_id))
            serialized = self._serialize_user(user) if user else None
            additional_claims = {
                "role": claims.get("role"),
                "username": claims.get("username")
            }
            
            access_token = create_access_token(
                identity=user_id,
                additional_claims=additional_claims,
                expires_delta=timedelta(hours=1)
            )
            
            return response(200, "Token refreshed successfully", {
                "access_token": access_token,
                "user": serialized,
            })
            
        except Exception as e:
            return response(500, str(e))
    
    def validate_token(self, user_id: int, claims: Dict[str, Any]):
        """ Validate current token """
        user = self.db.query(User).get(user_id)
        return response(200, "Token is valid", {
            "user_id": user_id,
            "username": claims.get("username"),
            "role": claims.get("role"),
            "permissions": effective_permissions(user) if user else [],
            "custom_role": (
                {"id": user.custom_role.id, "name": user.custom_role.name}
                if user and user.custom_role
                else None
            ),
        })

    def get_pending_employee_accounts(self):
        users = self.db.query(User).filter(
            User.role == UserRole.EMPLOYEE,
            User.approval_status == UserApprovalStatus.PENDING,
        ).order_by(User.created_at.asc()).all()
        return response(200, "Success", [
            self._serialize_user(user) | {
                "employee": user.employee.to_dict() if user.employee else None
            }
            for user in users
        ])

    def approve_employee_account(self, user_id: int, custom_role_id=None):
        user = self.db.query(User).get(user_id)
        if not user or user.role != UserRole.EMPLOYEE:
            return response(404, "Pending employee account not found")
        was_pending = user.approval_status == UserApprovalStatus.PENDING
        if custom_role_id is not None:
            from app.models.custom_roles import CustomRole
            custom_role = self.db.query(CustomRole).get(int(custom_role_id))
            if not custom_role:
                return response(404, "Custom role not found")
            if not custom_role.is_active:
                return response(400, "Custom role is inactive")
            user.custom_role_id = custom_role.id
        user.approval_status = UserApprovalStatus.ACTIVE
        self.db.commit()
        self.db.refresh(user)
        if was_pending:
            EmailService(self.db).send_employee_approval_event(user, approved=True)
        return response(200, "Employee account approved", self._serialize_user(user))

    def reject_employee_account(self, user_id: int):
        user = self.db.query(User).get(user_id)
        if not user or user.role != UserRole.EMPLOYEE:
            return response(404, "Pending employee account not found")
        was_pending = user.approval_status == UserApprovalStatus.PENDING
        user.approval_status = UserApprovalStatus.REJECTED
        self.db.commit()
        self.db.refresh(user)
        if was_pending:
            EmailService(self.db).send_employee_approval_event(user, approved=False)
        return response(200, "Employee account rejected", self._serialize_user(user))
    
    def _authenticate_user(self, identifier: str, password: str) -> Optional[User]:
        """ Authenticate user by username/email and password """
        try:
            normalized_identifier = identifier.lower()
            user = self.db.query(User).filter(
                (func.lower(User.username) == normalized_identifier)
                | (func.lower(User.email) == normalized_identifier)
            ).first()
            
            if not user:
                return None
            
            if not user.check_password(password):
                return None
            
            return user
            
        except SQLAlchemyError as e:
            self.db.rollback()
            print(f"Database error during authentication: {str(e)}")
            return None
    
    def _serialize_user(self, user: User) -> Dict[str, Any]:
        """ Serialize user object to dictionary """
        employee = user.employee
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role.value if hasattr(user.role, "value") else user.role,
            "approval_status": user.approval_status.value if hasattr(user.approval_status, "value") else user.approval_status,
            "gender": employee.gender.value if employee and employee.gender else None,
            "img_url": employee.img_url if employee and employee.img_url else None,
            "permissions": effective_permissions(user),
            "custom_role": (
                {"id": user.custom_role.id, "name": user.custom_role.name}
                if user.custom_role
                else None
            ),
            "created_at": user.created_at.isoformat() if user.created_at else None
        }