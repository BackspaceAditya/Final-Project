from flask import render_template, request, redirect, url_for, flash
from flask_login import login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import logging

from models import db, User
from utils import (
    validate_username,
    validate_password,
    sanitize_input,
    validate_email,
)

logger = logging.getLogger(__name__)


def register_auth_routes(app):
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if current_user.role == 'customer':
                return redirect(url_for('customer_dashboard'))
            else:
                return redirect(url_for('restaurant_dashboard'))
        return render_template('index.html')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            try:
                username = sanitize_input(request.form.get('username', ''))
                password = request.form.get('password', '')

                logger.info(f'Login attempt for username: {username}')

                is_valid_username, username_error = validate_username(username)
                if not is_valid_username:
                    flash(username_error, 'error')
                    return render_template('login.html')

                is_valid_password, password_error = validate_password(password)
                if not is_valid_password:
                    flash(password_error, 'error')
                    return render_template('login.html')

                if not username or not password:
                    flash('Please enter both username and password', 'error')
                    return render_template('login.html')

                user = User.query.filter_by(username=username).first()
                logger.info(f'User found in database: {user is not None}')

                if user and check_password_hash(user.password_hash, password):
                    login_result = login_user(user, remember=True)
                    logger.info(f'Flask-Login login_user result: {login_result}')
                    logger.info(f'User {username} logged in successfully')
                    flash('Login successful!', 'success')
                    if user.role == 'customer':
                        return redirect(url_for('customer_dashboard'))
                    else:
                        return redirect(url_for('restaurant_dashboard'))

                flash('Invalid username or password', 'error')
                logger.warning(f'Invalid credentials for username: {username}')
            except Exception as e:
                logger.error(f'Login error: {str(e)}')
                flash('An error occurred during login', 'error')

        return render_template('login.html')

    @app.route('/logout')
    @login_required
    def logout():
        username = current_user.username
        logout_user()
        logger.info(f'User {username} logged out')
        flash('You have been logged out', 'info')
        return redirect(url_for('index'))

    @app.route('/reset-password', methods=['GET', 'POST'])
    def reset_password():
        if request.method == 'POST':
            try:
                username = sanitize_input(request.form.get('username', ''))
                current_password = request.form.get('current_password', '')
                new_password = request.form.get('new_password', '')
                confirm_password = request.form.get('confirm_password', '')

                logger.info(f'Password change attempt for username: {username}')

                is_valid_username, username_error = validate_username(username)
                if not is_valid_username:
                    flash(username_error, 'error')
                    return render_template('reset_password.html')

                if not username or not current_password or not new_password or not confirm_password:
                    flash('Please fill in all fields', 'error')
                    return render_template('reset_password.html')

                is_valid_password, password_error = validate_password(new_password)
                if not is_valid_password:
                    flash(password_error, 'error')
                    return render_template('reset_password.html')

                if new_password != confirm_password:
                    flash('New password and confirm password do not match', 'error')
                    return render_template('reset_password.html')

                if current_password == new_password:
                    flash('New password must be different from current password', 'error')
                    return render_template('reset_password.html')

                user = User.query.filter_by(username=username).first()
                if not user:
                    flash('Username not found', 'error')
                    logger.warning(f'Username not found for password change: {username}')
                    return render_template('reset_password.html')

                if not check_password_hash(user.password_hash, current_password):
                    flash('Current password is incorrect', 'error')
                    logger.warning(f'Incorrect current password for username: {username}')
                    return render_template('reset_password.html')

                user.password_hash = generate_password_hash(new_password)
                db.session.commit()

                flash('Password changed successfully! You can now login with your new password.', 'success')
                logger.info(f'Password changed successfully for username: {username}')
                return redirect(url_for('login'))

            except Exception as e:
                logger.error(f'Password change error: {str(e)}')
                flash('An error occurred while changing password', 'error')

        return render_template('reset_password.html')

    @app.route('/debug/auth')
    def debug_auth():
        info = {
            'is_authenticated': current_user.is_authenticated,
            'user_id': getattr(current_user, 'id', None),
            'username': getattr(current_user, 'username', None),
            'role': getattr(current_user, 'role', None),
            'total_users': User.query.count()
        }
        return f"<pre>{info}</pre>"

    @app.route('/profile', methods=['GET', 'POST'])
    @login_required
    def profile():
        try:
            if request.method == 'POST':
                email = sanitize_input(request.form.get('email', ''))
                if not email:
                    flash('Email is required', 'error')
                    return render_template('profile.html')
                if len(email) < 5 or len(email) > 200:
                    flash('Email must be between 5 and 200 characters', 'error')
                    return render_template('profile.html')
                if not validate_email(email):
                    flash('Please enter a valid email address', 'error')
                    return render_template('profile.html')

                current_user.email = email
                db.session.commit()
                flash('Profile updated successfully', 'success')
                return redirect(url_for('profile'))
            return render_template('profile.html')
        except Exception as e:
            logger.error(f'Profile error: {str(e)}')
            flash('Failed to update profile', 'error')
            return render_template('profile.html')


