from flask import Flask
import click
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_restx import Api
from .database import db
from .config import Config
from flask_cors import CORS

migrate = Migrate()
jwt = JWTManager()

def create_app():
    app = Flask(__name__)
    app.url_map.strict_slashes = False
    app.config.from_object(Config)

    CORS(
        app,
        resources={r"/api/*": {"origins": "*"}},  
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    )

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    from .models import custom_roles
    

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return {
            'success': False,
            'message': 'Token has expired'
        }, 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        print(f"Invalid token error: {error}")
        return {
            'success': False,
            'message': f'Invalid token: {error}'
        }, 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return {
            'success': False,
            'message': 'Authorization token is missing'
        }, 401
    
    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return {
            'success': False,
            'message': 'Token has been revoked'
        }, 401

    authorizations = {
        'Bearer Auth': {
            'type': 'apiKey',
            'in': 'header',
            'name': 'Authorization',
            'description': "JWT Authorization header using the Bearer scheme. Example: \"Bearer {token}\""
        }
    }
    
    api = Api(
        app,
        version='1.0',
        title='Turbinz API',
        description='API Documentation for Turbinz Application',
        doc='/api/docs',
        authorizations=authorizations,
        security='Bearer Auth'
    )

    # Import namespaces
    from .routes import auth_ns, contact_ns, partner_ns, lead_ns, employee_ns, attendance_ns, vendor_ns, purchase_order_ns, quotation_ns, document_ns, items_ns,  expense_ns, schedule_ns, invoice_ns, payment_ns, approval_ns, specialization_ns, agreement_ns, scholarship_ns, project_ns, gform_ns, formdata_ns, teams_ns, training_batch_ns, training_program_ns
    from .routes import role_ns
    
    api.add_namespace(auth_ns, path="/api/auth")
    api.add_namespace(contact_ns, path="/api/contacts")
    api.add_namespace(partner_ns, path="/api/partners")
    api.add_namespace(lead_ns, path="/api/leads")
    api.add_namespace(vendor_ns, path="/api/vendors")
    api.add_namespace(employee_ns, path="/api/employees")
    api.add_namespace(attendance_ns, path="/api/attendances")
    api.add_namespace(quotation_ns, path="/api/quotations")
    api.add_namespace(purchase_order_ns, path="/api/purchase-orders")
    api.add_namespace(document_ns, path="/api/documents")
    api.add_namespace(items_ns, path="/api/items")
    api.add_namespace(expense_ns, path="/api/expenses")
    api.add_namespace(invoice_ns, path="/api/invoices")
    api.add_namespace(schedule_ns, path="/api/schedules")
    api.add_namespace(payment_ns, path="/api/payments")
    api.add_namespace(approval_ns, path="/api/approvals")
    api.add_namespace(agreement_ns, path="/api/agreements")
    api.add_namespace(specialization_ns, path="/api/specializations")
    api.add_namespace(scholarship_ns, path="/api/scholarships")
    api.add_namespace(project_ns, path="/api/projects")
    api.add_namespace(gform_ns, path="/api/gform")
    api.add_namespace(formdata_ns, path="/api/formdata")
    api.add_namespace(teams_ns, path="/api/teams")
    api.add_namespace(training_batch_ns, path="/api/training-batches")
    api.add_namespace(training_program_ns, path="/api/training-programs")
    api.add_namespace(role_ns, path="/api/roles")

    @app.cli.command("create-admin")
    @click.argument("username")
    def create_admin(username):
        """Create a new Admin account with a password entered securely in the terminal."""
        from sqlalchemy import func, or_
        from sqlalchemy.exc import IntegrityError, SQLAlchemyError
        from .models.users import User, UserRole

        username = username.strip()
        if not username:
            raise click.ClickException("Username cannot be empty")

        email = click.prompt("Admin email").strip().lower()
        if not email:
            raise click.ClickException("Email cannot be empty")

        existing_user = db.session.query(User).filter(
            or_(
                func.lower(User.username) == username.lower(),
                func.lower(User.email) == email,
            )
        ).first()
        if existing_user:
            raise click.ClickException(
                "Username or email is already in use; no account was changed"
            )

        password = click.prompt(
            "Admin password",
            hide_input=True,
            confirmation_prompt=True,
        )
        if len(password) < 8:
            raise click.ClickException("Password must be at least 8 characters long")

        admin = User(
            username=username,
            email=email,
            role=UserRole.ADMIN,
        )
        admin.set_password(password)
        db.session.add(admin)
        try:
            db.session.commit()
        except IntegrityError as error:
            db.session.rollback()
            raise click.ClickException(
                "Username or email conflicts with an existing account; no account was created"
            ) from error
        except SQLAlchemyError as error:
            db.session.rollback()
            app.logger.exception("Failed to create Admin account")
            raise click.ClickException(
                "Could not create Admin account; check the backend logs"
            ) from error

        click.echo(f"Admin account created for username: {username}")

    return app