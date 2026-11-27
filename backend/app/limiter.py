from slowapi import Limiter
from slowapi.util import get_remote_address

# Limits requests per client IP (see RATE_LIMIT in .env)
limiter = Limiter(key_func=get_remote_address)
