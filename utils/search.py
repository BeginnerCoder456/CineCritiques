"""
Search and filtering utilities for movies
"""
import sqlite3
from typing import List, Dict, Any, Optional


class MovieSearch:
    def __init__(self, db_file):
        self.db_file = db_file

    def search_movies(self, query: str = "", genre: str = "", min_rating: float = 0,
                      max_rating: float = 10, min_year: int = 0, max_year: int = 0,
                      sort_by: str = "title", sort_order: str = "asc", limit: int = 50) -> List[Dict[str, Any]]:
        """
        Advanced movie search with filtering and sorting

        Args:
            query: Search term for title, description, or director
            genre: Filter by genre
            min_rating: Minimum rating filter
            max_rating: Maximum rating filter
            min_year: Minimum release year (0 = any year)
            max_year: Maximum release year (0 = any year)
            sort_by: Sort field (title, rating, release_year, view_count)
            sort_order: Sort order (asc or desc)
            limit: Maximum number of results
        """
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        # Build the WHERE clause
        where_conditions = []
        params = []

        if query:
            where_conditions.append(
                "(title LIKE ? OR description LIKE ? OR director LIKE ?)")
            search_term = f"%{query}%"
            params.extend([search_term, search_term, search_term])

        if genre:
            where_conditions.append("genre LIKE ?")
            params.append(f"%{genre}%")

        # Add rating filter (using average from reviews)
        rating_subquery = """
            SELECT movie_id, AVG(rating) as avg_rating, COUNT(*) as review_count
            FROM reviews 
            GROUP BY movie_id
        """

        if min_rating > 0 or max_rating < 10:
            where_conditions.append(f"""
                id IN (
                    SELECT movie_id FROM ({rating_subquery})
                    WHERE avg_rating BETWEEN ? AND ?
                )
            """)
            params.extend([min_rating, max_rating])

        if min_year > 0:
            where_conditions.append("release_year >= ?")
            params.append(min_year)

        if max_year > 0:
            where_conditions.append("release_year <= ?")
            params.append(max_year)

        # Build the complete query
        base_query = """
            SELECT m.*, 
                   COALESCE(r.avg_rating, 0) as avg_rating,
                   COALESCE(r.review_count, 0) as review_count
            FROM movies m
            LEFT JOIN ({}) r ON m.id = r.movie_id
        """.format(rating_subquery)

        if where_conditions:
            base_query += " WHERE " + " AND ".join(where_conditions)

        # Add sorting
        sort_mapping = {
            "title": "m.title",
            "rating": "avg_rating",
            "release_year": "m.release_year",
            "view_count": "m.view_count",
            "newest": "m.release_year",
            "trending": "m.trending_score"
        }

        sort_field = sort_mapping.get(sort_by, "m.title")
        if sort_by == "newest":
            sort_order = "desc"

        base_query += f" ORDER BY {sort_field} {sort_order.upper()}"
        base_query += f" LIMIT {limit}"

        c.execute(base_query, params)
        results = []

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
                'avg_rating': row[14] or 0,
                'review_count': row[15] or 0
            }
            results.append(movie)

        conn.close()
        return results

    def get_all_genres(self) -> List[str]:
        """Get all unique genres from the database"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        c.execute(
            "SELECT DISTINCT genre FROM movies WHERE genre != '' AND genre IS NOT NULL")
        genres = []

        for row in c.fetchall():
            # Split comma-separated genres and flatten
            movie_genres = [g.strip() for g in row[0].split(',') if g.strip()]
            genres.extend(movie_genres)

        conn.close()
        return sorted(list(set(genres)))

    def get_trending_movies(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get trending movies based on recent views and ratings"""
        return self.search_movies(sort_by="trending", sort_order="desc", limit=limit)

    def get_recommendations(self, movie_id: int, limit: int = 6) -> List[Dict[str, Any]]:
        """Get movie recommendations based on similar genres and ratings"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        # Get the current movie's genre and rating
        c.execute("""
            SELECT m.genre, COALESCE(AVG(r.rating), 0) as avg_rating
            FROM movies m
            LEFT JOIN reviews r ON m.id = r.movie_id
            WHERE m.id = ?
            GROUP BY m.id
        """, (movie_id,))

        result = c.fetchone()
        if not result:
            conn.close()
            return []

        current_genre, current_rating = result

        # Find similar movies with similar genres and ratings
        similar_movies = self.search_movies(
            genre=current_genre.split(',')[0] if current_genre else '',
            min_rating=max(0, current_rating - 1),
            max_rating=min(5, current_rating + 1),
            sort_by="rating",
            sort_order="desc",
            limit=limit + 1  # +1 to exclude current movie
        )

        # Remove the current movie from recommendations
        recommendations = [
            movie for movie in similar_movies if movie['id'] != movie_id]

        conn.close()
        return recommendations[:limit]

    def update_movie_views(self, movie_id: int):
        """Increment view count and update trending score"""
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()

        # Increment view count
        c.execute(
            "UPDATE movies SET view_count = view_count + 1 WHERE id = ?", (movie_id,))

        # Update trending score (views + recent rating activity)
        c.execute("""
            UPDATE movies 
            SET trending_score = view_count + (
                SELECT COUNT(*) 
                FROM reviews 
                WHERE movie_id = ? AND datetime(timestamp) > datetime('now', '-7 days')
            ) * 5
            WHERE id = ?
        """, (movie_id, movie_id))

        conn.commit()
        conn.close()
