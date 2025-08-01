"""
Admin routes for movie management and site administration
"""
from flask import Blueprint, request, render_template, redirect, session, url_for, flash, jsonify
from werkzeug.utils import secure_filename
from datetime import datetime
import sqlite3
import os

from utils.auth import login_required, admin_required
from utils.validation import allowed_file, create_movie_slug
from utils.api import MarvelAPI, OMDBAPI, download_image
from utils.categorization import categorize_omdb_movie


admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/add_movie', methods=['GET', 'POST'])
@admin_required
def add_movie():
    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form.get('description', '').strip()
        section = request.form.get('section', 'General').strip()
        new_release = 1 if request.form.get('new_release') == 'on' else 0

        if not title:
            flash('Movie title is required.', 'error')
            return render_template('admin/add_movie.html')

        # Handle file upload
        img_filename = 'placeholder.png'
        if 'poster' in request.files:
            file = request.files['poster']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                # Add timestamp to avoid conflicts
                timestamp = str(int(datetime.now().timestamp()))
                name, ext = os.path.splitext(filename)
                img_filename = f"{name}_{timestamp}{ext}"

                from app_new import app
                filepath = os.path.join(
                    app.config['UPLOAD_FOLDER'], img_filename)
                file.save(filepath)

        # Create slug for URL
        slug = create_movie_slug(title)

        # Import DB_FILE from current module
        from flask import current_app
        DB_FILE = os.path.join(current_app.root_path, 'UserLogins.db')

        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()

        try:
            c.execute('''
                INSERT INTO movies (title, img, new_release, section, description, slug)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (title, img_filename, new_release, section, description, slug))
            conn.commit()
            flash(f'Movie "{title}" added successfully!', 'success')
            return redirect(url_for('main.home'))
        except sqlite3.IntegrityError:
            flash('A movie with this title already exists.', 'error')
        finally:
            conn.close()

    return render_template('admin/add_movie.html')


@admin_bp.route('/delete_movie', methods=['GET', 'POST'])
@admin_required
def delete_movie():
    from flask import current_app
    import os
    DB_FILE = os.path.join(current_app.root_path, 'UserLogins.db')

    if request.method == 'POST':
        movie_id = request.form.get('movie_id')
        if movie_id:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            # Get movie title for flash message
            c.execute('SELECT title FROM movies WHERE id=?', (movie_id,))
            movie = c.fetchone()
            if movie:
                # Delete associated reviews first
                c.execute('DELETE FROM reviews WHERE movie_id=?', (movie_id,))
                # Then delete the movie
                c.execute('DELETE FROM movies WHERE id=?', (movie_id,))
                conn.commit()
                flash(
                    f'Movie "{movie[0]}" and all its reviews deleted successfully!', 'success')
            else:
                flash('Movie not found.', 'error')
            conn.close()
        return redirect(url_for('admin.delete_movie'))

    # Get all movies for selection
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT id, title, section FROM movies ORDER BY title')
    movies = c.fetchall()
    conn.close()

    return render_template('admin/delete_movie.html', movies=movies)


@admin_bp.route('/import_movies', methods=['GET', 'POST'])
@admin_required
def import_movies():
    if request.method == 'POST':
        import_type = request.form.get('import_type')

        # Get API keys from environment
        marvel_public_key = os.environ.get(
            'MARVEL_PUBLIC_KEY', 'bdde5cc9991e23365e74d8f962e2e55a')
        marvel_private_key = os.environ.get(
            'MARVEL_PRIVATE_KEY', 'e3fe8cec8bc03d16451e3aecea8c84911bc4b417')
        omdb_api_key = os.environ.get('OMDB_API_KEY', 'f88a2694')

        from app_new import app

        imported_count = 0

        if import_type == 'marvel':
            marvel_api = MarvelAPI(marvel_public_key, marvel_private_key)
            movies = marvel_api.fetch_movies()

            for movie in movies:
                title = movie.get('title', 'Unknown Title')
                description = movie.get(
                    'description') or 'No description available.'
                img_url = None

                # Get image URL
                if movie.get('thumbnail'):
                    img_url = f"{movie['thumbnail']['path']}.{movie['thumbnail']['extension']}"

                # Download image
                img_filename = download_image(
                    img_url, title, app.config['UPLOAD_FOLDER']) if img_url else 'placeholder.png'

                # Save to database
                slug = create_movie_slug(title)

                from flask import current_app
                import os
                DB_FILE = os.path.join(current_app.root_path, 'UserLogins.db')
                conn = sqlite3.connect(DB_FILE)
                c = conn.cursor()

                try:
                    c.execute('''
                        INSERT INTO movies (title, img, section, description, slug)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (title, img_filename, 'Marvel Comics', description, slug))
                    conn.commit()
                    imported_count += 1
                except sqlite3.IntegrityError:
                    pass  # Movie already exists
                finally:
                    conn.close()

        elif import_type == 'omdb':
            omdb_api = OMDBAPI(omdb_api_key)
            movies = omdb_api.fetch_popular_movies()

            for movie in movies:
                title = movie.get('Title', 'Unknown Title')
                description = movie.get('Plot', 'No description available.')
                poster_url = movie.get('Poster')
                section = categorize_omdb_movie(movie)

                # Download poster
                img_filename = download_image(
                    poster_url, title, app.config['UPLOAD_FOLDER']) if poster_url != 'N/A' else 'placeholder.png'

                # Save to database
                slug = create_movie_slug(title)

                from flask import current_app
                import os
                DB_FILE = os.path.join(current_app.root_path, 'UserLogins.db')
                conn = sqlite3.connect(DB_FILE)
                c = conn.cursor()

                try:
                    c.execute('''
                        INSERT INTO movies (title, img, section, description, slug)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (title, img_filename, section, description, slug))
                    conn.commit()
                    imported_count += 1
                except sqlite3.IntegrityError:
                    pass  # Movie already exists
                finally:
                    conn.close()

        flash(f'Successfully imported {imported_count} movies!', 'success')
        return redirect(url_for('main.home'))

    return render_template('admin/import_movies.html')


@admin_bp.route('/remove_all_movies', methods=['GET', 'POST'])
@admin_required
def remove_all_movies():
    if request.method == 'POST':
        confirmation = request.form.get('confirmation')
        if confirmation == 'DELETE ALL MOVIES':
            from flask import current_app
            import os
            DB_FILE = os.path.join(current_app.root_path, 'UserLogins.db')
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()

            # Delete all reviews first (foreign key constraint)
            c.execute('DELETE FROM reviews')
            # Then delete all movies
            c.execute('DELETE FROM movies')
            conn.commit()
            conn.close()

            flash('All movies and reviews have been deleted!', 'success')
            return redirect(url_for('main.home'))
        else:
            flash('Incorrect confirmation text. No movies were deleted.', 'error')

    return render_template('admin/remove_all_movies.html')


@admin_bp.route('/admin_tools', methods=['GET', 'POST'])
@admin_required
def admin_tools():
    if request.method == 'POST':
        action = request.form.get('action')
        from flask import current_app
        import os
        DB_FILE = os.path.join(current_app.root_path, 'UserLogins.db')

        if action == 'update_highly_rated':
            # Update highly rated movies based on average ratings
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()

            # Reset all movies to not highly rated
            c.execute('UPDATE movies SET is_highly_rated = 0')

            # Find movies with average rating >= 4.0 and at least 3 reviews
            c.execute('''
                SELECT m.id 
                FROM movies m
                JOIN (
                    SELECT movie_id, AVG(rating) as avg_rating, COUNT(*) as review_count
                    FROM reviews 
                    GROUP BY movie_id
                    HAVING avg_rating >= 4.0 AND review_count >= 3
                ) r ON m.id = r.movie_id
            ''')

            highly_rated_ids = [row[0] for row in c.fetchall()]

            # Update these movies to highly rated
            for movie_id in highly_rated_ids:
                c.execute(
                    'UPDATE movies SET is_highly_rated = 1 WHERE id = ?', (movie_id,))

            conn.commit()
            conn.close()

            flash(
                f'Updated {len(highly_rated_ids)} movies to highly rated status!', 'success')

        elif action == 'cleanup_duplicates':
            # Remove duplicate movies (same title)
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()

            # Find duplicates and keep the one with most reviews
            c.execute('''
                DELETE FROM movies WHERE id NOT IN (
                    SELECT m1.id FROM movies m1
                    LEFT JOIN (
                        SELECT movie_id, COUNT(*) as review_count
                        FROM reviews GROUP BY movie_id
                    ) r ON m1.id = r.movie_id
                    WHERE m1.id = (
                        SELECT m2.id FROM movies m2
                        LEFT JOIN (
                            SELECT movie_id, COUNT(*) as rc
                            FROM reviews GROUP BY movie_id
                        ) r2 ON m2.id = r2.movie_id
                        WHERE m2.title = m1.title
                        ORDER BY COALESCE(r2.rc, 0) DESC, m2.id
                        LIMIT 1
                    )
                )
            ''')

            deleted_count = c.rowcount
            conn.commit()
            conn.close()

            flash(f'Removed {deleted_count} duplicate movies!', 'success')

    return render_template('admin/admin_tools.html')
