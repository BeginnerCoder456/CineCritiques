"""
User preferences routes (favorites, watchlist, theme)
"""
from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify
import sqlite3
import os
from utils.user_preferences import UserPreferences

preferences_bp = Blueprint('preferences', __name__)


def get_db_path():
    """Get database path"""
    from flask import current_app
    return os.path.join(current_app.root_path, 'UserLogins.db')


def login_required(f):
    """Decorator to require login"""
    from functools import wraps

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this feature.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)

    return decorated_function


@preferences_bp.route('/favorites')
@login_required
def favorites():
    """Show user's favorite movies"""
    user_id = session['user_id']
    preferences_util = UserPreferences(get_db_path())

    favorite_movies = preferences_util.get_user_favorites(user_id)

    # Process image URLs
    placeholder_url = url_for('static', filename='placeholder.png')
    for movie in favorite_movies:
        movie_img = movie['img'] if movie['img'] else placeholder_url
        if not movie_img.startswith(('http://', 'https://')):
            movie_img = url_for('static', filename=movie_img)
        movie['img'] = movie_img

    return render_template('favorites.html', movies=favorite_movies)


@preferences_bp.route('/watchlist')
@login_required
def watchlist():
    """Show user's watchlist"""
    user_id = session['user_id']
    preferences_util = UserPreferences(get_db_path())

    watchlist_movies = preferences_util.get_user_watchlist(user_id)

    # Process image URLs
    placeholder_url = url_for('static', filename='placeholder.png')
    for movie in watchlist_movies:
        movie_img = movie['img'] if movie['img'] else placeholder_url
        if not movie_img.startswith(('http://', 'https://')):
            movie_img = url_for('static', filename=movie_img)
        movie['img'] = movie_img

    return render_template('watchlist.html', movies=watchlist_movies)


@preferences_bp.route('/api/toggle-favorite', methods=['POST'])
@login_required
def toggle_favorite():
    """Add/remove movie from favorites"""
    user_id = session['user_id']
    movie_id = request.json.get('movie_id')

    if not movie_id:
        return jsonify({'success': False, 'error': 'Movie ID required'}), 400

    preferences_util = UserPreferences(get_db_path())

    # Check if already in favorites
    is_favorite = preferences_util.is_favorite(user_id, movie_id)

    if is_favorite:
        success = preferences_util.remove_from_favorites(user_id, movie_id)
        action = 'removed from'
    else:
        success = preferences_util.add_to_favorites(user_id, movie_id)
        action = 'added to'

    if success:
        return jsonify({
            'success': True,
            'is_favorite': not is_favorite,
            'message': f'Movie {action} favorites'
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Failed to update favorites'
        }), 500


@preferences_bp.route('/api/toggle-watchlist', methods=['POST'])
@login_required
def toggle_watchlist():
    """Add/remove movie from watchlist"""
    user_id = session['user_id']
    movie_id = request.json.get('movie_id')

    if not movie_id:
        return jsonify({'success': False, 'error': 'Movie ID required'}), 400

    preferences_util = UserPreferences(get_db_path())

    # Check if already in watchlist
    is_in_watchlist = preferences_util.is_in_watchlist(user_id, movie_id)

    if is_in_watchlist:
        success = preferences_util.remove_from_watchlist(user_id, movie_id)
        action = 'removed from'
    else:
        success = preferences_util.add_to_watchlist(user_id, movie_id)
        action = 'added to'

    if success:
        return jsonify({
            'success': True,
            'is_in_watchlist': not is_in_watchlist,
            'message': f'Movie {action} watchlist'
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Failed to update watchlist'
        }), 500


@preferences_bp.route('/api/set-theme', methods=['POST'])
@login_required
def set_theme():
    """Set user's theme preference"""
    user_id = session['user_id']
    theme = request.json.get('theme')

    if theme not in ['light', 'dark']:
        return jsonify({'success': False, 'error': 'Invalid theme'}), 400

    preferences_util = UserPreferences(get_db_path())
    preferences_util.set_user_theme(user_id, theme)

    # Update session
    session['theme'] = theme

    return jsonify({
        'success': True,
        'theme': theme,
        'message': f'Theme changed to {theme} mode'
    })


@preferences_bp.route('/api/get-theme')
@login_required
def get_theme():
    """Get user's theme preference"""
    user_id = session['user_id']
    preferences_util = UserPreferences(get_db_path())

    theme = preferences_util.get_user_theme(user_id)
    session['theme'] = theme

    return jsonify({
        'success': True,
        'theme': theme
    })
