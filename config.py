# config.py - Configuration settings
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# MySQL Database Configuration (from environment variables)
MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),  # Load from .env file
    "database": os.getenv("MYSQL_DATABASE", "attendance_system"),
}

# Flask Configuration (from environment variables)
FLASK_CONFIG = {
    "SECRET_KEY": os.getenv("FLASK_SECRET_KEY", "your-super-secret-key-change-this-in-production"),
    "DEBUG": os.getenv("FLASK_DEBUG", "True").lower() == "true",
}

# File paths
DATA_FOLDER = "data"
STUDENT_IMAGES_FOLDER = "data/student_images"
