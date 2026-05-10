"""
Rate limiting (slowapi). Auth routes use `@limiter.limit("10/minute")` per IP.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
