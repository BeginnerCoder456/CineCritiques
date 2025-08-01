"""
API utilities for fetching movie data from external services
"""
import requests
import json
import time
import hashlib
import os
from urllib.parse import urlencode


class MarvelAPI:
    def __init__(self, public_key, private_key):
        self.public_key = public_key
        self.private_key = private_key
        self.base_url = 'https://gateway.marvel.com/v1/public'

    def _get_auth_params(self):
        """Generate authentication parameters for Marvel API"""
        ts = str(int(time.time()))
        hash_string = ts + self.private_key + self.public_key
        hash_md5 = hashlib.md5(hash_string.encode()).hexdigest()
        return {
            'ts': ts,
            'apikey': self.public_key,
            'hash': hash_md5
        }

    def fetch_characters(self):
        """Fetch Marvel characters"""
        try:
            params = self._get_auth_params()
            params.update({
                'limit': 20,
                'orderBy': 'name'
            })

            response = requests.get(
                f"{self.base_url}/characters", params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data.get('data', {}).get('results', [])
        except Exception as e:
            print(f"Error fetching Marvel characters: {e}")
        return []

    def fetch_movies(self):
        """Fetch Marvel movies/series"""
        try:
            params = self._get_auth_params()
            params.update({
                'limit': 20,
                'orderBy': 'title'
            })

            response = requests.get(
                f"{self.base_url}/series", params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data.get('data', {}).get('results', [])
        except Exception as e:
            print(f"Error fetching Marvel movies: {e}")
        return []


class OMDBAPI:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = 'https://www.omdbapi.com'

    def fetch_popular_movies(self):
        """Fetch popular movies from OMDB"""
        popular_movies = [
            "The Shawshank Redemption", "The Godfather", "The Dark Knight",
            "Pulp Fiction", "Forrest Gump", "Inception", "The Matrix",
            "Goodfellas", "Schindler's List", "Fight Club", "Avatar",
            "Titanic", "Jurassic Park", "Star Wars", "Lord of the Rings",
            "Spider-Man", "Iron Man", "Batman Begins", "The Avengers"
        ]

        movies = []
        for title in popular_movies[:10]:  # Limit to avoid API rate limits
            try:
                params = {
                    'apikey': self.api_key,
                    't': title,
                    'plot': 'short'
                }

                response = requests.get(
                    self.base_url, params=params, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('Response') == 'True':
                        movies.append(data)

                time.sleep(0.1)  # Rate limiting

            except Exception as e:
                print(f"Error fetching movie '{title}': {e}")
                continue

        return movies


def download_image(image_url, title, static_folder):
    """Download image from URL and save to static folder"""
    if not image_url or image_url == 'N/A':
        return 'placeholder.png'

    try:
        # Create safe filename
        safe_title = "".join(c for c in title if c.isalnum()
                             or c in (' ', '-', '_')).rstrip()
        timestamp = str(int(time.time()))
        filename = f"{safe_title.replace(' ', '-')}_{timestamp}.jpg"
        filepath = os.path.join(static_folder, filename)

        # Download image
        response = requests.get(image_url, timeout=30)
        if response.status_code == 200:
            with open(filepath, 'wb') as f:
                f.write(response.content)
            return filename
        else:
            print(
                f"Failed to download image for {title}: HTTP {response.status_code}")

    except Exception as e:
        print(f"Error downloading image for {title}: {e}")

    return 'placeholder.png'
