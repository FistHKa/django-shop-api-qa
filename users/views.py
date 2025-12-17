"""Views for the users application.

Content:
    - User registration
    - User login (with safe `next` redirect)
    - User logout (POST only)
"""
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.urls import reverse
from django.conf import settings
from .forms import RegisterForm
from django.contrib import messages
from django.contrib.auth.forms import AuthenticationForm
from django.views.decorators.http import require_http_methods, require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect


@require_http_methods(['GET', 'POST'])
def register_user(request: HttpRequest) -> HttpResponse | HttpResponseRedirect:
    """
    Register a new user.

    Behavior:
        GET  -> render the registration form.
        POST -> validate and create a user; on success, redirect to login
                and show a success message, otherwise re-render with errors.

    Args:
        request: Current HTTP request.

    Returns:
        HttpResponse with rendered form or redirect to login.
    """
    if request.user.is_authenticated:
        return redirect(settings.LOGIN_REDIRECT_URL or reverse('shop:index'))

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Registered successfully.")
            return redirect('users:login')
        messages.error(request, "Please correct the errors below.")
    else:
        form = RegisterForm()

    return render(request, 'users/register.html', {'form': form})


@require_http_methods(['GET', 'POST'])
def login_user(request):
    """
    Authenticate and log in a user.

    Behavior:
        GET  -> render the login form page (preserving optional `next`).
        POST -> validate credentials:
                    - on success:
                        * log in the user,
                        * redirect to a safe `next` URL if present,
                        * otherwise fallback to LOGIN_REDIRECT_URL or shop:index;
                    - on failure:
                        * re-render with errors.

    Args:
        request: Current HTTP request.

    Returns:
        HttpResponse with rendered form or redirect after successful login.
    """
    if request.user.is_authenticated:
        return redirect(settings.LOGIN_REDIRECT_URL or reverse('shop:index'))

    next_url = request.POST.get('next') or request.GET.get('next')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)

            if not next_url or not url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                next_url = settings.LOGIN_REDIRECT_URL or reverse('shop:index')

            return redirect(next_url)

        messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm(request)

    return render(request, 'users/login.html', {'form': form, 'next': next_url})


@require_POST
def logout_user(request: HttpRequest) -> HttpResponseRedirect:
    """
    Log out the current user (POST only).

    Behavior:
        - Always logs out the user (if any).
        - Redirects to the shop index page with an info message.

    Args:
        request: Current HTTP request.

    Returns:
        HttpResponseRedirect to 'shop:index'.
    """
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('shop:index')
