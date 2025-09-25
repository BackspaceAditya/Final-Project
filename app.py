from flask import Flask, request
from flask_login import LoginManager
import logging
import os

# Initialize extensions
login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = '00110011'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///justeat.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Import and initialize db from models
    from models import db
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'login'

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(name)s %(message)s',
        handlers=[
            logging.FileHandler('app.log'),
            logging.StreamHandler()
        ]
    )

    @login_manager.user_loader
    def load_user(user_id):
        from models import User
        return User.query.get(int(user_id))

    # Currency formatting filter for clean INR amounts
    @app.template_filter('clean_inr')
    def clean_inr(value):
        """Format a numeric amount to clean INR like 500, 1,000, 2,000 (rounded to nearest 50)."""
        try:
            amount = float(value)
        except Exception:
            return "₹0"
        # Round to nearest 50 for neat display, then no decimals and add thousands separator
        rounded = int(round(amount / 50.0) * 50)
        return f"₹{rounded:,}"

    # Import modular routes
    from routes import (
        register_auth_routes,
        register_customer_routes,
        register_owner_routes,
    )
    register_auth_routes(app)
    register_customer_routes(app)
    register_owner_routes(app)

    # Prevent cached pages from being shown after logout (except static assets)
    @app.after_request
    def add_no_cache_headers(response):
        try:
            path = request.path or ''
            if not path.startswith('/static/'):
                response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
                response.headers['Pragma'] = 'no-cache'
                response.headers['Expires'] = '0'
        except Exception:
            # If anything goes wrong, still return the response safely
            pass
        return response

    return app

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        from models import db
        db.create_all()
    app.run(debug=True)
