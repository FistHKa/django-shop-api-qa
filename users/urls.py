"""
Url configuration for users application.

Routes:
    /register/ → Register a new user.
    /login/    → Log in an existing user.
    /logout/   → Log out the current user.
"""
from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    # User registration
    path('register/', views.register_user, name='register'),

    # User login
    path('login/', views.login_user, name='login'),

    # User logout
    path('logout/', views.logout_user, name='logout'),
]
