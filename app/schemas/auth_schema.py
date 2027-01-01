from flask_restx import fields, Model
from app.schemas.base_schema import BaseSchema

class AuthSchema(BaseSchema):
    
    @classmethod
    def register_schema(cls, namespace: Model):
        return namespace.model("RegisterRequest", {
            "username": fields.String(required=True, description="Username"),
            "email": fields.String(required=True, description="Email address"),
            "password": fields.String(required=True, description="Password"),
            "confirm_password": fields.String(required=True, description="Confirm password"),
            "role": fields.String(
                required=True,
                enum=["SCHOLARSHIP_APPLICANT", "EMPLOYEE"],
                description="Public signup account type",
            ),
            "account_type": fields.String(enum=["PARTICIPANT", "EMPLOYEE"]),
            "full_name": fields.String,
            "nickname": fields.String,
            "handphone": fields.String,
            "gender": fields.String(enum=["MALE", "FEMALE"]),
            "division": fields.String,
            "birth_place": fields.String,
            "birth_date": fields.String,
            "blood_type": fields.String,
            "religion": fields.String,
            "nationality": fields.String,
            "marital_status": fields.String,
            "ktp": fields.String,
            "npwp": fields.String,
            "driving_license": fields.String,
            "residence_address": fields.String,
            "permanent_address": fields.String,
        })
    
    @classmethod
    def login_schema(cls, namespace: Model):
        """ Schema for user login """
        return namespace.model("LoginRequest", {
            "identifier": fields.String(required=True, example="testuser", description="Username or Email"),
            "password": fields.String(required=True, example="password123", description="Password")
        })

    @classmethod
    def update_password_schema(cls, namespace: Model):
        return namespace.model("UpdatePasswordRequest", {
            "current_password": fields.String(required=True, description="Current password"),
            "new_password": fields.String(required=True, description="New password"),
            "confirm_password": fields.String(required=True, description="Confirm new password"),
        })
    
    @classmethod
    def user_response_schema(cls, namespace: Model):

        user_data = namespace.model("UserData", {
            "id": fields.Integer,
            "username": fields.String,
            "email": fields.String,
            "role": fields.String,
            "approval_status": fields.String,
            "permissions": fields.List(fields.String),
            "custom_role": fields.Nested(namespace.model("AuthCustomRole", {
                "id": fields.Integer,
                "name": fields.String,
            })),
            "gender": fields.String,
            "img_url": fields.String,
            "created_at": fields.String
        })
        
        return namespace.model("UserResponse", {
            **BaseSchema.get_schema(namespace),
            "data": fields.Nested(user_data)
        })
    
    @classmethod
    def token_response_schema(cls, namespace: Model):
        """ Schema for token response """
        user_data = namespace.model("TokenUserData", {
            "id": fields.Integer,
            "username": fields.String,
            "email": fields.String,
            "role": fields.String,
            "approval_status": fields.String,
            "permissions": fields.List(fields.String),
            "custom_role": fields.Nested(namespace.model("TokenAuthCustomRole", {
                "id": fields.Integer,
                "name": fields.String,
            })),
            "gender": fields.String,
            "img_url": fields.String,
            "created_at": fields.String
        })
        
        token_data = namespace.model("TokenData", {
            "access_token": fields.String,
            "refresh_token": fields.String,
            "user": fields.Nested(user_data)
        })
        
        return namespace.model("TokenResponse", {
            **BaseSchema.get_schema(namespace),
            "data": fields.Nested(token_data)
        })
    
    @classmethod
    def validate_response_schema(cls, namespace: Model):
        """ Schema for token validation response """
        validate_data = namespace.model("ValidateData", {
            "user_id": fields.Integer,
            "username": fields.String,
            "role": fields.String
        })
        
        return namespace.model("ValidateResponse", {
            **BaseSchema.get_schema(namespace),
            "data": fields.Nested(validate_data)
        })