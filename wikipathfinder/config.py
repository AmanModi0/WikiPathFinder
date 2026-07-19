"""
Constants and configuration for WikiPathFinder.
"""

API_BASE_URL = "https://en.wikipedia.org/w/api.php"
USER_AGENT = "WikiPathFinderBot/1.0 (https://github.com/example/wikipathfinder)"

# Limits
CONCURRENCY_LIMIT = 50     # Safe for Wikipedia API
MAX_RETRIES = 6            # Increased retries for rate limits
CACHE_TTL_DAYS = 7         # How long to keep cached Wikipedia links
HTTP_TIMEOUT = 15          # Aiohttp request timeout in seconds

DEFAULT_MAX_DEPTH = 6      # Max BFS rounds per direction (total depth 2x)
