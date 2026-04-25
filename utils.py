import re
import random
import string
from database import get_db

# Regex to validate that a URL starts with http:// or https://
URL_REGEX = re.compile(r'^(https?://)')


def is_valid_url(url):
    """Check if the URL starts with http:// or https://."""
    return bool(URL_REGEX.match(url))


def generate_short_code(length=6):
    """Generate a random alphanumeric short code."""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))


def unique_short_code():
    """Keep generating until we find a code not already in the DB."""
    with get_db() as conn:
        for _ in range(10):
            code = generate_short_code()
            exists = conn.execute(
                "SELECT 1 FROM urls WHERE short_code = ?", (code,)
            ).fetchone()
            if not exists:
                return code
    raise RuntimeError("Could not generate unique code")
