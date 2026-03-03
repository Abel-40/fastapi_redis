# app/db/__init__.py

from .base import Base
from .user import User

# This makes Base, and User available 
# directly from the 'app.db' package.