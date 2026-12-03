
import os
from datetime import datetime

from flask import Flask

from config import Config
from .extensions import db, login_manager, csrf


def create_app():

    # Create Flask application
    app = Flask(__name__)

    # Load application configuration
    app.config.from_object(Config)

    # Create instance folder if it does not exist
    os.makedirs(app.instance_path, exist_ok=True)

    # Initialise extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Flask-Login configuration
    login_manager.login_view = "main.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"

    # Make the current year available to templates
    @app.context_processor
    def inject_current_year():
        return {"now": datetime.now()}

    # Load authenticated user
    @login_manager.user_loader
    def load_user(user_id):

        from .models import User

        try:
            return db.session.get(User, int(user_id))
        except (ValueError, TypeError):
            return None

    # Register application routes
    from .routes import main

    app.register_blueprint(main)

    # Create database tables
    with app.app_context():

        from . import models

        db.create_all()

    return app
