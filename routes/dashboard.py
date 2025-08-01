"""
User dashboard    msg = ''
    active_tab = request.args.get('tab', 'details')

    # Import DB_FILE from current module
    from flask import current_app
    import os
    DB_FILE = os.path.join(current_app.root_path, 'UserLogins.db')account management routes
"""
from flask import Blueprint, request, render_template, session, url_for, flash
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import sqlite3
import os

from utils.auth import login_required


dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    msg = ''
    active_tab = request.args.get('tab', 'details')

    # Get DB_FILE path
    from flask import current_app
    import os
    DB_FILE = os.path.join(current_app.root_path, 'UserLogins.db')

    # Update name/email if form submitted
    if request.method == 'POST' and 'update_details' in request.form:
        full_name = request.form['full_name']
        email = request.form['email']
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('UPDATE users SET full_name=?, email=? WHERE id=?',
                  (full_name, email, session['user_id']))
        conn.commit()
        conn.close()
        session['full_name'] = full_name
        session['email'] = email
        msg = 'Details updated successfully!'
        active_tab = 'details'

    # Update profile info
    if request.method == 'POST' and 'update_profile' in request.form:
        bio = request.form['bio']
        contact_number = request.form['contact_number']
        profile_pic = session.get('profile_pic', '')

        if 'profile_pic' in request.files and request.files['profile_pic'].filename:
            file = request.files['profile_pic']
            filename = secure_filename(file.filename)
            filepath = os.path.join(os.path.dirname(
                os.path.dirname(__file__)), 'static', filename)
            file.save(filepath)
            profile_pic = filename

        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('UPDATE users SET bio=?, contact_number=?, profile_pic=? WHERE id=?',
                  (bio, contact_number, profile_pic, session['user_id']))
        conn.commit()
        conn.close()
        session['bio'] = bio
        session['contact_number'] = contact_number
        session['profile_pic'] = profile_pic
        msg = 'Profile updated successfully!'
        active_tab = 'profile'

    # Handle password change
    if request.method == 'POST' and 'change_password' in request.form:
        current_password = request.form['current_password']
        new_password = request.form['new_password']
        confirm_password = request.form['confirm_password']

        # Validate passwords
        if new_password != confirm_password:
            flash('New passwords do not match.', 'error')
            active_tab = 'password'
        elif len(new_password) < 6:
            flash('New password must be at least 6 characters long.', 'error')
            active_tab = 'password'
        else:
            # Verify current password
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute('SELECT password FROM users WHERE id=?',
                      (session['user_id'],))
            stored_password = c.fetchone()[0]

            password_valid = False
            if stored_password.startswith(('pbkdf2:', 'scrypt:', 'argon2:')):
                password_valid = check_password_hash(
                    stored_password, current_password)
            else:
                password_valid = (stored_password == current_password)

            if password_valid:
                # Update password
                hashed_password = generate_password_hash(new_password)
                c.execute('UPDATE users SET password=? WHERE id=?',
                          (hashed_password, session['user_id']))
                conn.commit()
                msg = 'Password changed successfully!'
                active_tab = 'password'
            else:
                flash('Current password is incorrect.', 'error')
                active_tab = 'password'

            conn.close()

    # Handle billing updates
    if request.method == 'POST' and 'update_billing' in request.form:
        card_number = request.form['card_number']
        card_name = request.form['card_name']
        expiry_date = request.form['expiry_date']
        billing_address = request.form['billing_address']

        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()

        # Store only last 4 digits for security
        card_last_four = card_number[-4:] if len(
            card_number) >= 4 else card_number
        created_date = datetime.now().strftime('%Y-%m-%d %H:%M')

        # Check if user already has billing info
        c.execute('SELECT id FROM billing WHERE user_id=?',
                  (session['user_id'],))
        existing = c.fetchone()

        if existing:
            c.execute('''UPDATE billing SET card_last_four=?, card_name=?, expiry_date=?, billing_address=? 
                        WHERE user_id=?''',
                      (card_last_four, card_name, expiry_date, billing_address, session['user_id']))
        else:
            c.execute('''INSERT INTO billing (user_id, card_last_four, card_name, expiry_date, billing_address, created_date)
                        VALUES (?, ?, ?, ?, ?, ?)''',
                      (session['user_id'], card_last_four, card_name, expiry_date, billing_address, created_date))

        conn.commit()
        conn.close()
        msg = 'Billing information updated successfully!'
        active_tab = 'billing'

    # Handle billing deletion
    if request.method == 'POST' and 'delete_billing' in request.form:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('DELETE FROM billing WHERE user_id=?', (session['user_id'],))
        conn.commit()
        conn.close()
        msg = 'Payment method deleted successfully!'
        active_tab = 'billing'

    # Fetch latest user info for session
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT full_name, email, join_date, profile_pic, bio, contact_number FROM users WHERE id=?',
              (session['user_id'],))
    row = c.fetchone()

    # Ensure billing table exists
    c.execute('''CREATE TABLE IF NOT EXISTS billing (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        card_last_four TEXT,
        card_name TEXT,
        expiry_date TEXT,
        billing_address TEXT,
        created_date TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')

    # Get billing information
    c.execute('SELECT card_last_four, card_name, expiry_date, billing_address FROM billing WHERE user_id=?',
              (session['user_id'],))
    billing_info = c.fetchone()

    # Get billing history (simulate some transactions)
    billing_history = [
        {'date': '2024-04-01', 'amount': '$12.99', 'status': 'Paid',
            'description': 'Premium Subscription'},
        {'date': '2024-03-01', 'amount': '$12.99', 'status': 'Paid',
            'description': 'Premium Subscription'},
        {'date': '2024-02-01', 'amount': '$12.99', 'status': 'Failed',
            'description': 'Premium Subscription'},
        {'date': '2024-01-01', 'amount': '$12.99',
            'status': 'Paid', 'description': 'Premium Subscription'}
    ]

    conn.close()

    if row:
        session['full_name'] = row[0] or ''
        session['email'] = row[1] or ''
        session['join_date'] = row[2] or ''
        session['profile_pic'] = row[3] or ''
        session['bio'] = row[4] or ''
        session['contact_number'] = row[5] or ''

    profile_pic_url = url_for('static', filename=session['profile_pic']) if session.get(
        'profile_pic') else url_for('static', filename='placeholder.png')

    return render_template('dashboard.html',
                           msg=msg,
                           profile_pic_url=profile_pic_url,
                           active_tab=active_tab,
                           user_billing=billing_info,
                           billing_history=billing_history)
