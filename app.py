"""
Main Flask application with blueprint architecture
"""
from flask import Flask, session, url_for
import os
from models.database import init_db, Database
from routes.main import main_bp
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.admin import admin_bp
from routes.preferences import preferences_bp


def create_app():
    app = Flask(__name__)
    # Use environment variable for secret key in production
    app.secret_key = os.environ.get(
        'SECRET_KEY', 'your-secret-key-here-change-in-production')

    # Initialize database
    init_db()

    # Create database instance for analytics
    DB_FILE = os.path.join(os.path.dirname(__file__), 'UserLogins.db')
    db = Database(DB_FILE)

    # Register blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(preferences_bp)

    # Make database analytics function available to templates
    @app.template_global()
    def get_analytics_data():
        return db.get_analytics_data()

    # Template context processors
    @app.context_processor
    def inject_user_theme():
        """Inject user theme into all templates"""
        theme = session.get('theme', 'light')
        return {'user_theme': theme}

    @app.context_processor
    def inject_user_info():
        """Inject user info into all templates"""
        user_info = {
            'is_logged_in': 'user_id' in session,
            'user_id': session.get('user_id'),
            'username': session.get('username'),
            'full_name': session.get('full_name'),
            'is_admin': session.get('is_admin', False)
        }
        return {'user_info': user_info}

    return app


# Create app instance for deployment platforms
app = create_app()


if __name__ == '__main__':
    app = create_app()
    # Use environment variables for production
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') != 'production'
    app.run(debug=debug, host='0.0.0.0', port=port)
