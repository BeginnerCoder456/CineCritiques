"""
Database models and utilities for the Movie Review application
"""
import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash


class Database:
    def __init__(self, db_file):
        self.db_file = db_file

    def get_connection(self):
        return sqlite3.connect(self.db_file)

    def init_db(self):
        """Initialize database with all required tables"""
        conn = self.get_connection()
        c = conn.cursor()

        # Users table
        c.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT CHECK(role IN ('admin', 'student')) NOT NULL,
                full_name TEXT,
                email TEXT,
                join_date TEXT,
                profile_pic TEXT,
                bio TEXT,
                contact_number TEXT
            )
        ''')

        # Add missing columns if they don't exist
        self._add_missing_columns(c)

        # Movies table
        c.execute('''
            CREATE TABLE IF NOT EXISTS movies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL UNIQUE,
                img TEXT,
                new_release INTEGER DEFAULT 0,
                section TEXT DEFAULT 'General',
                description TEXT DEFAULT '',
                slug TEXT UNIQUE,
                is_highly_rated INTEGER DEFAULT 0,
                genre TEXT DEFAULT '',
                director TEXT DEFAULT '',
                release_year INTEGER DEFAULT 0,
                imdb_rating REAL DEFAULT 0.0,
                view_count INTEGER DEFAULT 0,
                trending_score INTEGER DEFAULT 0
            )
        ''')

        # Reviews table
        c.execute('''
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                rating REAL NOT NULL,
                review_text TEXT,
                timestamp TEXT,
                FOREIGN KEY(movie_id) REFERENCES movies(id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        ''')

        # Reviewer reviews table
        c.execute('''
            CREATE TABLE IF NOT EXISTS reviewer_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reviewer_id INTEGER NOT NULL,
                reviewer_username TEXT NOT NULL,
                reviewer_user_id INTEGER NOT NULL,
                reviewer_username_who_reviewed TEXT NOT NULL,
                rating REAL NOT NULL,
                review_text TEXT,
                timestamp TEXT,
                FOREIGN KEY(reviewer_id) REFERENCES users(id),
                FOREIGN KEY(reviewer_user_id) REFERENCES users(id)
            )
        ''')

        # Billing table
        c.execute('''
            CREATE TABLE IF NOT EXISTS billing (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                card_last_four TEXT,
                card_name TEXT,
                expiry_date TEXT,
                billing_address TEXT,
                created_date TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        ''')

        # User favorites table
        c.execute('''
            CREATE TABLE IF NOT EXISTS user_favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                movie_id INTEGER NOT NULL,
                added_date TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(movie_id) REFERENCES movies(id),
                UNIQUE(user_id, movie_id)
            )
        ''')

        # User watchlist table
        c.execute('''
            CREATE TABLE IF NOT EXISTS user_watchlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                movie_id INTEGER NOT NULL,
                added_date TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(movie_id) REFERENCES movies(id),
                UNIQUE(user_id, movie_id)
            )
        ''')

        # User preferences table
        c.execute('''
            CREATE TABLE IF NOT EXISTS user_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                theme TEXT DEFAULT 'light',
                preferred_genres TEXT DEFAULT '',
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        ''')

        # Seed initial data if needed
        self._seed_initial_data(c)

        conn.commit()
        conn.close()

    def _add_missing_columns(self, cursor):
        """Add missing columns to users table"""
        cursor.execute("PRAGMA table_info(users)")
        cols = [row[1] for row in cursor.fetchall()]

        missing_columns = {
            'full_name': 'ALTER TABLE users ADD COLUMN full_name TEXT',
            'email': 'ALTER TABLE users ADD COLUMN email TEXT',
            'join_date': 'ALTER TABLE users ADD COLUMN join_date TEXT',
            'profile_pic': 'ALTER TABLE users ADD COLUMN profile_pic TEXT',
            'bio': 'ALTER TABLE users ADD COLUMN bio TEXT',
            'contact_number': 'ALTER TABLE users ADD COLUMN contact_number TEXT'
        }

        for column, sql in missing_columns.items():
            if column not in cols:
                cursor.execute(sql)

        # Also check movies table for new columns
        cursor.execute("PRAGMA table_info(movies)")
        movie_cols = [row[1] for row in cursor.fetchall()]

        missing_movie_columns = {
            'genre': 'ALTER TABLE movies ADD COLUMN genre TEXT DEFAULT ""',
            'director': 'ALTER TABLE movies ADD COLUMN director TEXT DEFAULT ""',
            'release_year': 'ALTER TABLE movies ADD COLUMN release_year INTEGER DEFAULT 0',
            'imdb_rating': 'ALTER TABLE movies ADD COLUMN imdb_rating REAL DEFAULT 0.0',
            'view_count': 'ALTER TABLE movies ADD COLUMN view_count INTEGER DEFAULT 0',
            'trending_score': 'ALTER TABLE movies ADD COLUMN trending_score INTEGER DEFAULT 0'
        }

        for column, sql in missing_movie_columns.items():
            if column not in movie_cols:
                cursor.execute(sql)

    def _seed_initial_data(self, cursor):
        """Add initial movie data if the database is empty"""
        cursor.execute('SELECT COUNT(*) FROM movies')
        if cursor.fetchone()[0] == 0:
            placeholder = 'placeholder.png'
            movies = [
                ("The Great Adventure", placeholder, 1,
                 "New Releases", "A thrilling journey of discovery."),
                ("Space Odyssey", placeholder, 1, "New Releases",
                 "An epic voyage through the stars."),
                ("Mystery Island", placeholder, 1, "New Releases",
                 "A suspenseful tale on a remote island."),
                ("Comedy Night", placeholder, 0, "New to Stream",
                 "A night of laughter and fun."),
                ("Romance in Paris", placeholder, 0, "New to Stream",
                 "A love story set in the city of lights."),
                ("Action Heroes", placeholder, 0, "New to Stream",
                 "Heroes rise in this action-packed film.")
            ]
            cursor.executemany(
                'INSERT INTO movies (title, img, new_release, section, description) VALUES (?, ?, ?, ?, ?)',
                movies
            )

    def get_analytics_data(self):
        """Get comprehensive analytics data for the admin dashboard"""
        try:
            conn = self.get_connection()
            c = conn.cursor()

            analytics = {}

            # Basic counts
            c.execute('SELECT COUNT(*) FROM movies')
            analytics['total_movies'] = c.fetchone()[0]

            c.execute('SELECT COUNT(*) FROM reviews')
            analytics['total_reviews'] = c.fetchone()[0]

            c.execute('SELECT COUNT(*) FROM users')
            analytics['total_users'] = c.fetchone()[0]

            # Average rating across all movies
            c.execute('SELECT AVG(rating) FROM reviews')
            avg_rating = c.fetchone()[0]
            analytics['avg_rating'] = f"{avg_rating:.1f}⭐" if avg_rating else "N/A"

            # Top rated movies (with at least 2 reviews)
            c.execute('''
                SELECT m.title, AVG(r.rating) as avg_rating, COUNT(r.id) as review_count
                FROM movies m
                JOIN reviews r ON m.id = r.movie_id
                GROUP BY m.id, m.title
                HAVING review_count >= 2
                ORDER BY avg_rating DESC, review_count DESC
                LIMIT 5
            ''')
            top_movies = []
            for row in c.fetchall():
                top_movies.append({
                    'title': row[0],
                    'avg_rating': f"{row[1]:.1f}",
                    'review_count': row[2]
                })
            analytics['top_movies'] = top_movies

            # Most active reviewers
            c.execute('''
                SELECT username, COUNT(*) as review_count
                FROM reviews
                GROUP BY username
                ORDER BY review_count DESC
                LIMIT 5
            ''')
            top_reviewers = []
            for row in c.fetchall():
                top_reviewers.append({
                    'username': row[0],
                    'review_count': row[1]
                })
            analytics['top_reviewers'] = top_reviewers

            # Movie categories for pie chart
            c.execute('''
                SELECT section, COUNT(*) as count
                FROM movies
                GROUP BY section
                ORDER BY count DESC
            ''')
            categories = []
            for row in c.fetchall():
                categories.append({
                    'section': row[0],
                    'count': row[1]
                })
            analytics['categories'] = categories

            conn.close()
            return analytics

        except Exception as e:
            print(f"Error getting analytics data: {e}")
            return {
                'total_movies': 0,
                'total_reviews': 0,
                'total_users': 0,
                'avg_rating': "N/A",
                'top_movies': [],
                'top_reviewers': [],
                'categories': []
            }


# Module-level convenience function
def init_db():
    """Initialize the database with default file path"""
    db_file = os.path.join(os.path.dirname(
        os.path.dirname(__file__)), 'UserLogins.db')
    database = Database(db_file)
    database.init_db()
    return database
