from .base import *


# prod-config

DEBUG = False
ALLOWED_HOSTS = ['example.com']

# Basic security settings
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
