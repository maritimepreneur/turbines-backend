import re

from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required
from sqlalchemy.exc import IntegrityError

from app.database import db
from app.models.custom_roles import CustomRole
from app.models.users import User
from app.utils import ALL_PERMISSIONS, permission_required, response


role_ns = Namespace("roles", description="Custom role and permission management")


def slugify(value):
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "role"


@role_ns.route("/")
class RoleList(Resource):
    @jwt_required()
    @permission_required("roles.manage")
    def get(self):
        roles = db.session.query(CustomRole).order_by(CustomRole.name.asc()).all()
        return response(200, "Success", [role.to_dict() for role in roles])

    @jwt_required()
    @permission_required("roles.manage")
    def post(self):
        data = request.get_json(silent=True) or {}
        name = str(data.get("name") or "").strip()
        description = str(data.get("description") or "").strip() or None
        permissions = data.get("permissions") or []
        if not name:
            return response(400, "Role name is required")
        if not isinstance(permissions, list):
            return response(400, "Permissions must be an array")
        invalid = sorted(set(permissions) - set(ALL_PERMISSIONS))
        if invalid:
            return response(400, f"Invalid permission keys: {', '.join(invalid)}")

        role = CustomRole(
            name=name,
            slug=str(data.get("slug") or "").strip() or slugify(name),
            description=description,
            permissions=permissions,
            is_active=data.get("is_active", True),
        )
        db.session.add(role)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return response(409, "Role name or slug already exists")
        db.session.refresh(role)
        return response(201, "Custom role created", role.to_dict())


@role_ns.route("/permissions")
class PermissionList(Resource):
    @jwt_required()
    def get(self):
        return response(200, "Success", ALL_PERMISSIONS)


@role_ns.route("/<int:role_id>")
class RoleDetail(Resource):
    @jwt_required()
    @permission_required("roles.manage")
    def put(self, role_id):
        role = db.session.query(CustomRole).get(role_id)
        if not role:
            return response(404, "Custom role not found")
        data = request.get_json(silent=True) or {}
        if "name" in data:
            name = str(data.get("name") or "").strip()
            if not name:
                return response(400, "Role name is required")
            role.name = name
        if "slug" in data:
            role.slug = str(data.get("slug") or "").strip() or slugify(role.name)
        if "description" in data:
            role.description = str(data.get("description") or "").strip() or None
        if "permissions" in data:
            permissions = data.get("permissions")
            if not isinstance(permissions, list):
                return response(400, "Permissions must be an array")
            invalid = sorted(set(permissions) - set(ALL_PERMISSIONS))
            if invalid:
                return response(400, f"Invalid permission keys: {', '.join(invalid)}")
            role.permissions = permissions
        if "is_active" in data:
            role.is_active = bool(data["is_active"])
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return response(409, "Role name or slug already exists")
        db.session.refresh(role)
        return response(200, "Custom role updated", role.to_dict())

    @jwt_required()
    @permission_required("roles.manage")
    def delete(self, role_id):
        role = db.session.query(CustomRole).get(role_id)
        if not role:
            return response(404, "Custom role not found")
        if role.users:
            return response(409, "Custom role is still assigned to users")
        db.session.delete(role)
        db.session.commit()
        return response(200, "Custom role deleted", {"id": role_id})


@role_ns.route("/users")
class RoleUserList(Resource):
    @jwt_required()
    @permission_required("roles.manage", "users.approve")
    def get(self):
        users = db.session.query(User).order_by(User.username.asc()).all()
        return response(200, "Success", [
            {
                **user.to_dict(),
                "custom_role": (
                    {"id": user.custom_role.id, "name": user.custom_role.name}
                    if user.custom_role
                    else None
                ),
            }
            for user in users
        ])


@role_ns.route("/users/<int:user_id>/assign")
class RoleAssignment(Resource):
    @jwt_required()
    @permission_required("roles.manage")
    def patch(self, user_id):
        user = db.session.query(User).get(user_id)
        if not user:
            return response(404, "User not found")
        data = request.get_json(silent=True) or {}
        role_id = data.get("custom_role_id")
        if role_id is None:
            user.custom_role_id = None
        else:
            role = db.session.query(CustomRole).get(int(role_id))
            if not role:
                return response(404, "Custom role not found")
            if not role.is_active:
                return response(400, "Custom role is inactive")
            user.custom_role_id = role.id
        db.session.commit()
        db.session.refresh(user)
        return response(200, "Custom role assigned", {
            "id": user.id,
            "username": user.username,
            "custom_role": (
                {"id": user.custom_role.id, "name": user.custom_role.name}
                if user.custom_role
                else None
            ),
        })
