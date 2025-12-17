from .base import *


DEBUG = True
ALLOWED_HOSTS: list[str] = []

# Mail -> to console
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
