import os

class Config:

    # Secret Key
    SECRET_KEY = "gymsecret"

    # Database
    DATABASE = "database.db"

    # Upload folder
    UPLOAD_FOLDER = "static/uploads"

    # Email configuration
    MAIL_SERVER = "smtp.gmail.com"
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = "youremail@gmail.com"
    MAIL_PASSWORD = "APP_PASSWORD"

    # Allowed file uploads
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}