"""
Authentication routes (login, register, logout)
"""
from flask import Blueprint, request, render_template, redirect, session, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import sqlite3

from utils.validation import validate_email, validate_password


auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        if not username or not password:
            flash('Please fill in all fields.', 'error')
            return render_template('login.html')

        # Import DB_FILE from current module
        from flask import current_app
        import os
        DB_FILE = os.path.join(current_app.root_path, 'UserLogins.db')

        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute(
            'SELECT id, password, role, full_name, email, join_date FROM users WHERE username=?',
            (username,)
        )
        user = c.fetchone()

        if user:
            # Check if password is hashed or plain text (for backwards compatibility)
            password_valid = False
            if user[1].startswith(('pbkdf2:', 'scrypt:', 'argon2:')):
                password_valid = check_password_hash(user[1], password)
            else:
                password_valid = (user[1] == password)

            if password_valid:
                session['user_id'] = user[0]
                session['username'] = username
                session['role'] = user[2]
                session['full_name'] = user[3] or ''
                session['email'] = user[4] or ''
                session['join_date'] = user[5] or ''
                conn.close()
                flash(f'Welcome back, {username}!', 'success')
                return redirect(url_for('main.home'))

        conn.close()
        flash('Invalid username or password. Please try again.', 'error')

    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form['full_name'].strip()
        email = request.form['email'].strip()
        username = request.form['username'].strip()
        password = request.form['password']
        role = request.form['role']

        # Validation
        errors = []

        if not all([full_name, email, username, password]):
            errors.append('All fields are required.')

        if not validate_email(email):
            errors.append('Please enter a valid email address.')

        password_valid = validate_password(password)
        if not password_valid:
            errors.append('Password must be at least 6 characters long.')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('register.html')

        join_date = datetime.now().strftime('%Y-%m-%d')
        hashed_password = generate_password_hash(password)

        # Import DB_FILE from current module
        from flask import current_app
        import os
        DB_FILE = os.path.join(current_app.root_path, 'UserLogins.db')

        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        try:
            c.execute(
                'INSERT INTO users (username, password, role, full_name, email, join_date) VALUES (?, ?, ?, ?, ?, ?)',
                (username, hashed_password, role, full_name, email, join_date)
            )
            conn.commit()
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('auth.login'))
        except sqlite3.IntegrityError:
            flash('Username already exists. Please choose a different one.', 'error')
            return render_template('register.html')
        finally:
            conn.close()

    return render_template('register.html')


@auth_bp.route('/logout')
def logout():
    username = session.get('username', 'User')
    session.clear()
    flash(f'Goodbye, {username}! You have been logged out.', 'info')
    return redirect(url_for('main.home'))
