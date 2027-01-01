from sqlalchemy.orm import Session
from sqlalchemy import or_, desc, asc, func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from flask_jwt_extended import get_jwt, get_jwt_identity
from flask import current_app
from datetime import datetime
from app.models.employees import (
    BloodType,
    Employee,
    EmployeeGender,
    EmployeeStatus,
    MaritalStatus,
    Religion,
)
from app.models.users import User, UserRole, UserApprovalStatus
from app.services.base_service import BaseService
from app.utils import response

class EmployeeService(BaseService):
    def __init__(self, db: Session):
        super().__init__(db, Employee)

    def _generate_code(self):
        """Generate the next employee ID without colliding with remaining users."""
        employee_codes = self.db.query(Employee.employee_code).all()
        usernames = self.db.query(User.username).all()
        used_numbers = []

        for (value,) in [*employee_codes, *usernames]:
            prefix, separator, suffix = (value or "").rpartition("-")
            if separator and prefix == "EMP" and suffix.isdigit():
                used_numbers.append(int(suffix))

        return f"EMP-{max(used_numbers, default=0) + 1:04d}"

    def get_current_employee_profile(self):
        """Get Profile by Token"""
        emp = self.db.query(Employee).filter(Employee.user_id == get_jwt_identity()).first()
        return response(200, "Success", emp.to_dict()) if emp else response(404, "Profile not found", None)

    def get_all_employees(self):
        """Get All dengan Serialisasi (Menggunakan Super tapi di-convert)"""
        try:
            data = [
                employee.to_dict()
                for employee in self.db.query(Employee).order_by(Employee.id.asc()).all()
            ]
            return response(200, "Success", data)
        except SQLAlchemyError as error:
            self.db.rollback()
            current_app.logger.exception("Failed to retrieve employees")
            detail = str(getattr(error, "orig", error)).lower()
            if (
                "no such column" in detail
                or "does not exist" in detail
                or "no such table" in detail
            ):
                return response(
                    500,
                    "Employee database schema is outdated. Apply the latest backend migrations.",
                )
            return response(500, "Could not load employee records. Check the backend logs.")

    def get_employee_by_id(self, id):
        """Get One dengan Serialisasi"""
        emp = self._get_by_id(id)
        if not emp:
            return response(404, "Not Found", None)
        if not self._can_access_employee(emp):
            return response(403, "Forbidden: employee profile access denied")
        return response(200, "Success", emp.to_dict())

    @staticmethod
    def _can_access_employee(employee):
        role = get_jwt().get("role")
        if role not in {"USER", "EMPLOYEE", "FINANCE"}:
            return True
        return str(employee.user_id) == str(get_jwt_identity())

    def create_employee(self, data):
        """Create dengan Validasi & Auto Code"""
        uid = get_jwt_identity()
        if self.db.query(Employee).filter(Employee.user_id == uid).first():
            return response(400, "User already linked")
        if 'nickname' in data and self.db.query(Employee).filter(Employee.nickname == data['nickname']).first():
            return response(400, "Nickname exists")
        
        data.update({"user_id": uid, "employee_code": self._generate_code()})
        return super().create(data)

    def provision_employee(self, data):
        """Create an employee record and its login account as one transaction."""
        required_fields = (
            "full_name",
            "gender",
            "email",
            "handphone",
            "division",
            "role",
        )
        employee_data = {
            field: data.get(field).strip()
            for field in required_fields
            if isinstance(data.get(field), str)
        }

        missing_fields = [
            field
            for field in required_fields
            if not employee_data.get(field)
        ]
        if missing_fields:
            return response(400, f"Required employee fields are missing: {', '.join(missing_fields)}")
        employee_data["nickname"] = (
            str(data.get("nickname") or "").strip()
            or employee_data["full_name"].split()[0]
        )

        password = data.get("password")
        if not isinstance(password, str) or len(password) < 8:
            return response(400, "Password must be at least 8 characters long")

        birth_date = data.get("birth_date")
        if isinstance(birth_date, str) and birth_date.strip():
            try:
                employee_data["birth_date"] = datetime.strptime(
                    birth_date.strip(), "%Y-%m-%d"
                ).date()
            except ValueError:
                return response(400, "Birth date must use YYYY-MM-DD format")

        if employee_data["gender"] not in EmployeeGender.__members__:
            return response(400, "Invalid gender")
        for field, enum_type in (
            ("religion", Religion),
            ("blood_type", BloodType),
        ):
            value = data.get(field)
            if isinstance(value, str) and value.strip():
                employee_data[field] = value.strip()
                if employee_data[field] not in enum_type.__members__:
                    return response(400, f"Invalid {field.replace('_', ' ')}")

        account_role_name = data.get("account_role", "EMPLOYEE")
        if not isinstance(account_role_name, str) or account_role_name not in {
            "EMPLOYEE",
            "FINANCE",
        }:
            return response(400, "Account role must be EMPLOYEE or FINANCE")
        account_role = UserRole[account_role_name]

        for field in ("marital_status", "driving_license", "npwp"):
            value = data.get(field)
            if isinstance(value, str) and value.strip():
                employee_data[field] = value.strip()
        if (
            employee_data.get("marital_status")
            and employee_data["marital_status"] not in MaritalStatus.__members__
        ):
            return response(400, "Invalid marital status")

        email = employee_data["email"].lower()
        employee_data["email"] = email
        existing_user = self.db.query(User).filter(func.lower(User.email) == email).first()
        if existing_user and (
            existing_user.role != UserRole.EMPLOYEE or existing_user.employee is not None
        ):
            return response(409, "Email already registered")
        if self.db.query(Employee).filter(func.lower(Employee.email) == email).first():
            return response(409, "Email already assigned to an employee")
        if self.db.query(Employee).filter(
            Employee.nickname == employee_data["nickname"]
        ).first():
            return response(409, "Employee nickname already exists")

        employee_code = self._generate_code()

        try:
            if existing_user:
                user = existing_user
                user.username = employee_code
                user.email = email
                user.role = account_role
                user.approval_status = UserApprovalStatus.ACTIVE
                user.set_password(password)
            else:
                user = User(
                    username=employee_code,
                    email=email,
                    role=account_role,
                    approval_status=UserApprovalStatus.ACTIVE,
                )
                user.set_password(password)
                self.db.add(user)
                self.db.flush()

            custom_role_id = data.get("custom_role_id")
            if custom_role_id is not None:
                from app.models.custom_roles import CustomRole
                custom_role = self.db.query(CustomRole).get(int(custom_role_id))
                if not custom_role:
                    return response(404, "Custom role not found")
                if not custom_role.is_active:
                    return response(400, "Custom role is inactive")
                user.custom_role_id = custom_role.id

            employee_data.update({
                "employee_code": employee_code,
                "employment_status": EmployeeStatus.ACTIVE,
                "img_url": data.get("img_url") or "",
                "signature_img_url": data.get("signature_img_url") or "",
                "signature_scale": data.get("signature_scale") or 1.0,
                "user_id": user.id,
                "created_by": int(get_jwt_identity()),
                "updated_by": int(get_jwt_identity()),
            })
            employee = Employee(**employee_data)
            self.db.add(employee)
            self.db.commit()
            self.db.refresh(employee)
            return response(201, "Employee account created successfully", employee.to_dict())
        except IntegrityError as error:
            self.db.rollback()
            current_app.logger.exception(
                "Employee provisioning failed due to a database integrity constraint"
            )
            detail = str(error.orig).lower()
            column_name = getattr(getattr(error.orig, "diag", None), "column_name", None)
            constraint_name = getattr(
                getattr(error.orig, "diag", None), "constraint_name", None
            )

            if (
                column_name in {"marital_status", "driving_license", "npwp"}
                and ("not null" in detail or "null value" in detail)
            ):
                return response(
                    500,
                    "Employee database migrations are outdated. Apply the latest backend migrations.",
                )

            constraint_messages = {
                "uq_emplyee_code": "Employee ID is already in use",
                "uq_employee_nickname": "Employee nickname is already in use",
                "uq_user_username": "Employee username is already in use",
                "uq_user_email": "Email is already registered",
            }
            if constraint_name in constraint_messages:
                return response(409, constraint_messages[constraint_name])

            if "employees.nickname" in detail:
                return response(409, "Employee nickname is already in use")
            if "employees.employee_code" in detail:
                return response(409, "Employee ID is already in use")
            if "users.username" in detail:
                return response(409, "Employee username is already in use")
            if "users.email" in detail:
                return response(409, "Email is already registered")
            return response(
                409,
                "Employee account conflicts with existing database data. Refresh the list and check the employee ID, nickname, and email.",
            )
        except SQLAlchemyError:
            self.db.rollback()
            current_app.logger.exception("Failed to provision employee")
            return response(500, "Could not create employee account")

    def update_employment_status(self, employee_id, status):
        if not isinstance(status, str) or status not in EmployeeStatus.__members__:
            return response(400, "Employment status must be ACTIVE, LEAVE, RESIGNED, or TERMINATED")

        employee = self._get_by_id(employee_id)
        if not employee:
            return response(404, "Employee not found")

        try:
            employee.employment_status = EmployeeStatus[status]
            employee.updated_by = int(get_jwt_identity())
            self.db.commit()
            self.db.refresh(employee)
            return response(200, "Employee status updated successfully", employee.to_dict())
        except SQLAlchemyError:
            self.db.rollback()
            current_app.logger.exception("Failed to update employee status")
            return response(500, "Could not update employee status")

    def update(self, id, data):
        """Update dengan proteksi employee_code"""
        employee = self._get_by_id(id)
        if not employee:
            return response(404, "Not Found", None)
        if not self._can_access_employee(employee):
            return response(403, "Forbidden: employee profile access denied")
        data.pop('employee_code', None)
        return super().update(id, data)

    def delete(self, id):
        """Permanently remove a departed employee and the associated login."""
        employee = self._get_by_id(id)
        if not employee:
            return response(404, "Employee not found")
        if employee.employment_status not in {
            EmployeeStatus.RESIGNED,
            EmployeeStatus.TERMINATED,
        }:
            return response(
                409,
                "Only resigned or terminated employees can be permanently deleted",
            )

        employee_code = employee.employee_code
        linked_user = employee.user
        try:
            self.db.delete(employee)
            if linked_user:
                self.db.delete(linked_user)
            self.db.commit()
            return response(
                200,
                "Employee and login account deleted successfully",
                {"employee_code": employee_code},
            )
        except IntegrityError:
            self.db.rollback()
            current_app.logger.exception(
                "Employee deletion blocked by related records: %s", employee_code
            )
            return response(
                409,
                "Employee cannot be deleted while related records still exist",
            )
        except SQLAlchemyError:
            self.db.rollback()
            current_app.logger.exception("Failed to delete employee: %s", employee_code)
            return response(500, "Could not delete employee")

    def get_employee_list_filter(self, payload):
        """Search & Filter Compact Version"""
        try:
            q = self.db.query(Employee)
            
            if s := payload.get('search'):
                term = f"%{s}%"
                q = q.filter(or_(Employee.full_name.ilike(term), Employee.nickname.ilike(term), Employee.employee_code.ilike(term)))

            for key, col in [('religions', Employee.religion), ('blood_types', Employee.blood_type), ('marital_statuses', Employee.marital_status)]:
                if val := payload.get(key): q = q.filter(col.in_(val))

            sort_col = getattr(Employee, payload.get('sort_by', 'id'), Employee.id)
            q = q.order_by(asc(sort_col) if payload.get('sort_order', 'DESC') == 'ASC' else desc(sort_col))
            
            page, size = payload.get('page_number', 1), payload.get('page_size', 25)
            total = q.count()
            data = [x.to_dict() for x in q.offset((page - 1) * size).limit(size).all()]

            return response(200, "Success", {
                "list": data,
                "pagination": {"current_page": page, "page_size": size, "total_pages": (total + size - 1) // size, "total_items": total}
            })
        except Exception as e:
            return response(500, f"Error: {str(e)}")