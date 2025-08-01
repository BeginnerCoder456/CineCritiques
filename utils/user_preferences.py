"""
User preferences and favorites management
"""
import sqlite3
from datetime import datetime
from typing import List, Dict, Any


class UserPreferences:
    def __init__(self, db_file):
        self.db_file = db_file

    def get_user_theme(self, user_id: int) -> str:
        """Get user's theme preference"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        c.execute(
            "SELECT theme FROM user_preferences WHERE user_id = ?", (user_id,))
        result = c.fetchone()

        conn.close()
        return result[0] if result else 'light'

    def set_user_theme(self, user_id: int, theme: str):
        """Set user's theme preference"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        c.execute("""
            INSERT OR REPLACE INTO user_preferences (user_id, theme)
            VALUES (?, ?)
        """, (user_id, theme))

        conn.commit()
        conn.close()

    def add_to_favorites(self, user_id: int, movie_id: int) -> bool:
        """Add movie to user's favorites"""
        try:
            conn = sqlite3.connect(self.db_file)
            c = conn.cursor()

            c.execute("""
                INSERT INTO user_favorites (user_id, movie_id, added_date)
                VALUES (?, ?, ?)
            """, (user_id, movie_id, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            # Already in favorites
            return False

    def remove_from_favorites(self, user_id: int, movie_id: int) -> bool:
        """Remove movie from user's favorites"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        c.execute("DELETE FROM user_favorites WHERE user_id = ? AND movie_id = ?",
                  (user_id, movie_id))

        success = c.rowcount > 0
        conn.commit()
        conn.close()
        return success

    def add_to_watchlist(self, user_id: int, movie_id: int) -> bool:
        """Add movie to user's watchlist"""
        try:
            conn = sqlite3.connect(self.db_file)
            c = conn.cursor()

            c.execute("""
                INSERT INTO user_watchlist (user_id, movie_id, added_date)
                VALUES (?, ?, ?)
            """, (user_id, movie_id, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            # Already in watchlist
            return False

    def remove_from_watchlist(self, user_id: int, movie_id: int) -> bool:
        """Remove movie from user's watchlist"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        c.execute("DELETE FROM user_watchlist WHERE user_id = ? AND movie_id = ?",
                  (user_id, movie_id))

        success = c.rowcount > 0
        conn.commit()
        conn.close()
        return success

    def get_user_favorites(self, user_id: int) -> List[Dict[str, Any]]:
        """Get user's favorite movies"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        c.execute("""
            SELECT m.*, uf.added_date,
                   COALESCE(AVG(r.rating), 0) as avg_rating,
                   COALESCE(COUNT(r.id), 0) as review_count
            FROM user_favorites uf
            JOIN movies m ON uf.movie_id = m.id
            LEFT JOIN reviews r ON m.id = r.movie_id
            WHERE uf.user_id = ?
            GROUP BY m.id, uf.added_date
            ORDER BY uf.added_date DESC
        """, (user_id,))

        favorites = []
        for row in c.fetchall():
            movie = {
                'id': row[0],
                'title': row[1],
                'img': row[2],
                'new_release': row[3],
                'section': row[4],
                'description': row[5],
                'slug': row[6],
                'is_highly_rated': row[7],
                'genre': row[8] or '',
                'director': row[9] or '',
                'release_year': row[10] or 0,
                'imdb_rating': row[11] or 0.0,
                'view_count': row[12] or 0,
                'trending_score': row[13] or 0,
                'added_date': row[14],
                'avg_rating': row[15],
                'review_count': row[16]
            }
            favorites.append(movie)

        conn.close()
        return favorites

    def get_user_watchlist(self, user_id: int) -> List[Dict[str, Any]]:
        """Get user's watchlist"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        c.execute("""
            SELECT m.*, uw.added_date,
                   COALESCE(AVG(r.rating), 0) as avg_rating,
                   COALESCE(COUNT(r.id), 0) as review_count
            FROM user_watchlist uw
            JOIN movies m ON uw.movie_id = m.id
            LEFT JOIN reviews r ON m.id = r.movie_id
            WHERE uw.user_id = ?
            GROUP BY m.id, uw.added_date
            ORDER BY uw.added_date DESC
        """, (user_id,))

        watchlist = []
        for row in c.fetchall():
            movie = {
                'id': row[0],
                'title': row[1],
                'img': row[2],
                'new_release': row[3],
                'section': row[4],
                'description': row[5],
                'slug': row[6],
                'is_highly_rated': row[7],
                'genre': row[8] or '',
                'director': row[9] or '',
                'release_year': row[10] or 0,
                'imdb_rating': row[11] or 0.0,
                'view_count': row[12] or 0,
                'trending_score': row[13] or 0,
                'added_date': row[14],
                'avg_rating': row[15],
                'review_count': row[16]
            }
            watchlist.append(movie)

        conn.close()
        return watchlist

    def is_favorite(self, user_id: int, movie_id: int) -> bool:
        """Check if movie is in user's favorites"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        c.execute("SELECT 1 FROM user_favorites WHERE user_id = ? AND movie_id = ?",
                  (user_id, movie_id))

        result = c.fetchone() is not None
        conn.close()
        return result

    def is_in_watchlist(self, user_id: int, movie_id: int) -> bool:
        """Check if movie is in user's watchlist"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        c.execute("SELECT 1 FROM user_watchlist WHERE user_id = ? AND movie_id = ?",
                  (user_id, movie_id))

        result = c.fetchone() is not None
        conn.close()
        return result
