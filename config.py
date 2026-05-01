import os

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "supersecretkey")
    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DB = os.getenv("MYSQL_DB", "agriculture_01")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
    UPLOAD_FOLDER = "static/uploads"
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024