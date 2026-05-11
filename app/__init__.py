"""
MapSchool Application Factory.

Creates and configures the Flask application using the factory pattern.
"""

import os
from flask import Flask, render_template
from config import config_by_name


def create_app(config_name=None):
    """Create and configure the Flask application.

    Args:
        config_name: Configuration name ('development', 'production', 'testing').
                     Defaults to FLASK_ENV environment variable or 'development'.

    Returns:
        Configured Flask application instance.
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name['development']))

    # Ensure upload folder exists
    upload_folder = app.config.get('UPLOAD_FOLDER', 'app/static/uploads')
    os.makedirs(upload_folder, exist_ok=True)

    # Initialize extensions
    _register_extensions(app)

    # Register blueprints
    _register_blueprints(app)

    # Register error handlers
    _register_error_handlers(app)

    # Register template context processors
    _register_context_processors(app)

    return app


def _register_extensions(app):
    """Initialize Flask extensions with the app instance."""
    from app.extensions import db, login_manager, mail, migrate, csrf

    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        """Load user by ID for Flask-Login."""
        return db.session.get(User, int(user_id))


def _register_blueprints(app):
    """Register all application blueprints."""
    from app.routes.auth import auth_bp
    from app.routes.admin import admin_bp
    from app.routes.spaces import spaces_bp
    from app.routes.schedules import schedules_bp
    from app.routes.notices import notices_bp
    from app.routes.applicant import applicant_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(spaces_bp)
    app.register_blueprint(schedules_bp)
    app.register_blueprint(notices_bp)
    app.register_blueprint(applicant_bp)


def _register_error_handlers(app):
    """Register custom error pages."""

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template('errors/500.html'), 500


def _register_context_processors(app):
    """Register Jinja2 context processors available in all templates."""
    from datetime import datetime

    @app.context_processor
    def inject_now():
        return {'now': datetime.now()}
