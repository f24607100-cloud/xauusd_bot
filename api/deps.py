"""
FastAPI dependencies.
"""

from db.session import get_db

# Re-export for convenience
__all__ = ["get_db"]
