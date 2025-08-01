"""
Main application routes (home, search, trending)
"""
from flask import Blueprint, request, render_template, session, url_for, flash, redirect, jsonify
import sqlite3
import os
from utils.search import MovieSearch
from utils.user_preferences import UserPreferences


main_bp = Blueprint('main', __name__)


def get_db_path():
    """Get database path"""
    from flask import current_app
    return os.path.join(current_app.root_path, 'UserLogins.db')


# Initialize utilities
def get_search_util():
    return MovieSearch(get_db_path())


def get_preferences_util():
    return UserPreferences(get_db_path())


@main_bp.route('/', methods=['GET'])
def home():
    placeholder_url = url_for('static', filename='placeholder.png')
    query = request.args.get('q', '').strip()

    # Get filter parameters
    genre_filter = request.args.get('genre', '').strip()
    min_rating = request.args.get('min_rating', type=float)
    max_rating = request.args.get('max_rating', type=float)
    min_year = request.args.get('min_year', type=int)
    max_year = request.args.get('max_year', type=int)
    sort_by = request.args.get('sort_by', 'title')

    search_util = get_search_util()

    # Use advanced search if filters are applied
    if any([query, genre_filter, min_rating, max_rating, min_year, max_year]):
        movies = search_util.search_movies(
            query=query,
            genre=genre_filter,
            min_rating=min_rating or 0,
            max_rating=max_rating or 10,
            min_year=min_year or 0,
            max_year=max_year or 0,
            sort_by=sort_by
        )

        # Group movies by section
        section_movies = {}
        for movie in movies:
            section = movie.get('section', 'Other')
            if section not in section_movies:
                section_movies[section] = []

            # Process image URL
            movie_img = movie['img'] if movie['img'] else placeholder_url
            if not movie_img.startswith(('http://', 'https://')):
                movie_img = url_for('static', filename=movie_img)
            movie['img'] = movie_img

            section_movies[section].append(movie)

        total_movies = len(movies)
    else:
        # Default behavior - show all movies grouped by section
        DB_FILE = get_db_path()
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()

        # Get all unique sections from the database
        c.execute('SELECT DISTINCT section FROM movies ORDER BY section')
        sections = [row[0] for row in c.fetchall()]

        section_movies = {}
        total_movies = 0

        for section in sections:
            c.execute('''
                SELECT m.id, m.title, m.img, m.slug, m.description, m.genre, m.director, 
                       m.release_year, m.imdb_rating, m.view_count,
                       COALESCE(AVG(r.rating), 0) as avg_rating,
                       COALESCE(COUNT(r.id), 0) as review_count
                FROM movies m
                LEFT JOIN reviews r ON m.id = r.movie_id
                WHERE m.section = ?
                GROUP BY m.id
                ORDER BY m.title
            ''', (section,))

            movies = []
            for row in c.fetchall():
                movie_img = row[2] if row[2] else placeholder_url
                if not movie_img.startswith(('http://', 'https://')):
                    movie_img = url_for('static', filename=movie_img)

                movies.append({
                    'id': row[0],
                    'title': row[1],
                    'img': movie_img,
                    'slug': row[3] or str(row[0]),
                    'description': row[4] or '',
                    'genre': row[5] or '',
                    'director': row[6] or '',
                    'release_year': row[7] or 0,
                    'imdb_rating': row[8] or 0.0,
                    'view_count': row[9] or 0,
                    'avg_rating': row[10],
                    'review_count': row[11]
                })

            if movies:
                section_movies[section] = movies
                total_movies += len(movies)

        # Add "Highly Rated" section
        c.execute('''
            SELECT m.id, m.title, m.img, m.slug, m.description, m.genre, m.director, 
                   m.release_year, m.imdb_rating, m.view_count,
                   COALESCE(AVG(r.rating), 0) as avg_rating,
                   COALESCE(COUNT(r.id), 0) as review_count
            FROM movies m
            LEFT JOIN reviews r ON m.id = r.movie_id
            WHERE m.is_highly_rated = 1
            GROUP BY m.id
            ORDER BY m.title
        ''')

        highly_rated_movies = []
        for row in c.fetchall():
            movie_img = row[2] if row[2] else placeholder_url
            if not movie_img.startswith(('http://', 'https://')):
                movie_img = url_for('static', filename=movie_img)

            highly_rated_movies.append({
                'id': row[0],
                'title': row[1],
                'img': movie_img,
                'slug': row[3] or str(row[0]),
                'description': row[4] or '',
                'genre': row[5] or '',
                'director': row[6] or '',
                'release_year': row[7] or 0,
                'imdb_rating': row[8] or 0.0,
                'view_count': row[9] or 0,
                'avg_rating': row[10],
                'review_count': row[11]
            })

        if highly_rated_movies:
            section_movies['Highly Rated'] = highly_rated_movies

        conn.close()

    # Get available genres for filter dropdown
    available_genres = search_util.get_all_genres()

    # Welcome message for logged-in users
    welcome_msg = ''
    if session.get('user_id'):
        user_name = session.get('full_name') or session.get('username')
        welcome_msg = f'''
        <div style="background: linear-gradient(135deg, #f7bfc7, #e8a2ae); padding: 16px; border-radius: 12px; margin-bottom: 24px; text-align: center;">
            <h3 style="margin: 0; color: #231818;">Welcome back, {user_name}! 🎬</h3>
            <p style="margin: 8px 0 0 0; color: #666;">Ready to discover and review some amazing movies?</p>
        </div>
        '''

    # Search results message
    search_results_msg = ''
    if any([query, genre_filter, min_rating, max_rating, min_year, max_year]):
        filter_descriptions = []
        if query:
            filter_descriptions.append(f'"{query}"')
        if genre_filter:
            filter_descriptions.append(f'genre: {genre_filter}')
        if min_rating or max_rating:
            rating_range = f"rating: {min_rating or 0}-{max_rating or 10}"
            filter_descriptions.append(rating_range)
        if min_year or max_year:
            year_range = f"year: {min_year or 'any'}-{max_year or 'any'}"
            filter_descriptions.append(year_range)

        filter_text = ', '.join(filter_descriptions)
        search_results_msg = f'''
        <div style="background: #e3f2fd; padding: 16px; border-radius: 8px; margin-bottom: 24px;">
            <h3 style="margin: 0; color: #1976d2;">Search Results for {filter_text}</h3>
            <p style="margin: 8px 0 0 0; color: #666;">Found {total_movies} movie(s) matching your criteria.</p>
        </div>
        '''

    return render_template('home.html',
                           section_movies=section_movies,
                           welcome_msg=welcome_msg,
                           search_results_msg=search_results_msg,
                           available_genres=available_genres,
                           current_filters={
                               'query': query,
                               'genre': genre_filter,
                               'min_rating': min_rating,
                               'max_rating': max_rating,
                               'min_year': min_year,
                               'max_year': max_year,
                               'sort_by': sort_by
                           })


@main_bp.route('/trending')
def trending():
    """Show trending movies page"""
    search_util = get_search_util()
    trending_movies = search_util.get_trending_movies(limit=20)

    placeholder_url = url_for('static', filename='placeholder.png')

    # Process image URLs
    for movie in trending_movies:
        movie_img = movie['img'] if movie['img'] else placeholder_url
        if not movie_img.startswith(('http://', 'https://')):
            movie_img = url_for('static', filename=movie_img)
        movie['img'] = movie_img

    return render_template('trending.html', movies=trending_movies)


@main_bp.route('/movie/<int:movie_id>')
def movie_detail(movie_id):
    """Show movie detail page with recommendations"""
    search_util = get_search_util()
    preferences_util = get_preferences_util()

    # Update view count
    search_util.update_movie_views(movie_id)

    # Get movie details
    DB_FILE = get_db_path()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    c.execute('''
        SELECT m.id, m.title, m.img, m.description, m.genre, m.director, 
               m.release_year, m.imdb_rating, m.view_count, m.section,
               COALESCE(AVG(r.rating), 0) as avg_rating,
               COALESCE(COUNT(r.id), 0) as review_count
        FROM movies m
        LEFT JOIN reviews r ON m.id = r.movie_id
        WHERE m.id = ?
        GROUP BY m.id
    ''', (movie_id,))

    row = c.fetchone()
    if not row:
        flash('Movie not found', 'error')
        return redirect(url_for('main.home'))

    movie = {
        'id': row[0],
        'title': row[1],
        'img': row[2],
        'description': row[3],
        'genre': row[4] or '',
        'director': row[5] or '',
        'release_year': row[6] or 0,
        'imdb_rating': row[7] or 0.0,
        'view_count': row[8] or 0,
        'section': row[9],
        'avg_rating': row[10],
        'review_count': row[11]
    }

    # Process image URL
    placeholder_url = url_for('static', filename='placeholder.png')
    movie_img = movie['img'] if movie['img'] else placeholder_url
    if not movie_img.startswith(('http://', 'https://')):
        movie_img = url_for('static', filename=movie_img)
    movie['img'] = movie_img

    # Check user preferences if logged in
    is_favorite = False
    is_in_watchlist = False
    if 'user_id' in session:
        user_id = session['user_id']
        is_favorite = preferences_util.is_favorite(user_id, movie_id)
        is_in_watchlist = preferences_util.is_in_watchlist(user_id, movie_id)

    # Get recommendations
    recommendations = search_util.get_recommendations(movie_id, limit=6)
    for rec in recommendations:
        rec_img = rec['img'] if rec['img'] else placeholder_url
        if not rec_img.startswith(('http://', 'https://')):
            rec_img = url_for('static', filename=rec_img)
        rec['img'] = rec_img

    # Get reviews
    c.execute('''
        SELECT r.id, r.rating, r.review_text, r.created_at, u.username, u.full_name
        FROM reviews r
        JOIN users u ON r.user_id = u.id
        WHERE r.movie_id = ?
        ORDER BY r.created_at DESC
    ''', (movie_id,))

    reviews = []
    for row in c.fetchall():
        reviews.append({
            'id': row[0],
            'rating': row[1],
            'review_text': row[2],
            'created_at': row[3],
            'username': row[4],
            'full_name': row[5]
        })

    conn.close()

    return render_template('movie_detail.html',
                           movie=movie,
                           reviews=reviews,
                           recommendations=recommendations,
                           is_favorite=is_favorite,
                           is_in_watchlist=is_in_watchlist)
