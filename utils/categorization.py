"""
Movie categorization utilities
"""


def get_movie_categories(movie):
    """Get single best category for a movie (no overlapping categories)"""
    title = movie.get('title', '').lower()
    genre = movie.get('genre', '').lower()

    # Define major franchises
    mcu_movies = [
        'iron man', 'thor', 'captain america', 'avengers', 'guardians of the galaxy',
        'black panther', 'doctor strange', 'ant-man', 'captain marvel', 'black widow',
        'spider-man: homecoming', 'spider-man: far from home', 'spider-man: no way home'
    ]

    dc_movies = [
        'superman', 'batman', 'wonder woman', 'aquaman', 'justice league',
        'the flash', 'green lantern', 'shazam', 'joker', 'harley quinn'
    ]

    # Major Franchise categories (highest priority - return immediately)
    if any(mcu in title for mcu in mcu_movies):
        return ['Marvel Cinematic Universe']
    elif any(dc in title for dc in dc_movies):
        return ['DC Universe']
    elif 'harry potter' in title or 'fantastic beasts' in title:
        return ['Harry Potter Universe']

    # Genre-based categories (return first match only to prevent overlapping)
    if 'animation' in genre:
        return ['Animation']
    elif 'action' in genre:
        return ['Action & Adventure']
    elif 'adventure' in genre:
        return ['Action & Adventure']
    elif 'comedy' in genre:
        return ['Comedy']
    elif 'drama' in genre:
        return ['Drama']
    elif 'sci-fi' in genre or 'science fiction' in genre:
        return ['Science Fiction']
    elif 'fantasy' in genre:
        return ['Fantasy']
    elif 'horror' in genre:
        return ['Horror']
    elif 'thriller' in genre:
        return ['Thriller']
    elif 'romance' in genre:
        return ['Romance']
    elif 'musical' in genre or 'music' in genre:
        return ['Musicals']
    elif 'sport' in genre or any(sport in title for sport in ['football', 'basketball', 'baseball', 'hockey', 'boxing', 'sandlot', 'mighty ducks']):
        return ['Sports']
    elif 'family' in genre:
        return ['Family']
    elif 'crime' in genre:
        return ['Crime']
    elif 'war' in genre:
        return ['War']
    elif 'western' in genre:
        return ['Western']
    elif 'mystery' in genre:
        return ['Mystery']

    # Family-friendly rating as fallback
    movie_rating = movie.get('rated', '')
    if movie_rating in ['G', 'PG']:
        return ['Family']

    # Default category if no specific genre found
    return ['General Movies']


def categorize_omdb_movie(movie):
    """Categorize OMDB movie into appropriate section"""
    categories = get_movie_categories(movie)
    return categories[0] if categories else 'General Movies'
