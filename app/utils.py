from functools import wraps
from flask_jwt_extended import verify_jwt_in_request, get_jwt, get_jwt_identity
from flask import jsonify
from app.database import db


ALL_PERMISSIONS = [
    "bizdev.view", "bizdev.manage",
    "finance.view", "finance.manage",
    "operation.view", "operation.manage",
    "hr.view", "hr.manage",
    "training.view", "training.manage", "training.interview",
    "employee.self",
    "users.approve", "roles.manage",
]

DEFAULT_ROLE_PERMISSIONS = {
    "ADMIN": ALL_PERMISSIONS,
    "BIZDEV": ["bizdev.view", "bizdev.manage"],
    "FINANCE": ["finance.view", "finance.manage", "employee.self"],
    "OPERATION": ["operation.view", "operation.manage", "employee.self"],
    "HR": ["hr.view", "hr.manage", "users.approve", "employee.self"],
    "EMPLOYEE": ["employee.self"],
    "USER": ["employee.self"],
    "SCHOLARSHIP_APPLICANT": ["training.view"],
}


def effective_permissions(user):
    role = user.role.value if hasattr(user.role, "value") else str(user.role)
    if role == "ADMIN":
        return list(ALL_PERMISSIONS)
    if user.custom_role_id and user.custom_role and user.custom_role.is_active:
        return list(user.custom_role.permissions or [])
    return list(DEFAULT_ROLE_PERMISSIONS.get(role, []))

def response(code: int = None, message: str = None, data: dict = None):
    _response = {"message": message}
    if code is not None:
        _response.update({"code": code})
    if data is not None:
        _response.update({"data": data})
    return _response, code


def role_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()

            user_role = claims.get("role")
            if user_role not in allowed_roles:
                return {
                    "code": 403,
                    "message": "Forbidden: insufficient role"
                }, 403
            
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def permission_required(*required_permissions):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            user_role = claims.get("role")
            if user_role == "ADMIN":
                return fn(*args, **kwargs)

            user_id = get_jwt_identity()
            if not user_id:
                return {"code": 403, "message": "Forbidden: insufficient permission"}, 403

            from app.models.users import User

            user = db.session.query(User).get(int(user_id))
            if not user:
                return {"code": 403, "message": "Forbidden: insufficient permission"}, 403
            permissions = set(effective_permissions(user))
            if not set(required_permissions).intersection(permissions):
                return {"code": 403, "message": "Forbidden: insufficient permission"}, 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator