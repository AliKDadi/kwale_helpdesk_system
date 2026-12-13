from django.shortcuts import redirect
from django.urls import resolve, Resolver404

# Paths a user with must_change_password=True is still allowed to visit,
# so they can actually complete the change (and log out) without being
# stuck in a redirect loop.
EXEMPT_PATH_NAMES = {"change_password", "logout"}


class ForcePasswordChangeMiddleware:
    """Redirects members who are still on their admin-assigned default
    password to the change-password page before they can use the rest
    of the system."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user and user.is_authenticated:
            profile = getattr(user, "profile", None)
            if profile and profile.must_change_password:
                if request.path.startswith("/static/") or request.path.startswith("/media/"):
                    return self.get_response(request)
                try:
                    match = resolve(request.path_info)
                    resolved_name = match.url_name
                except Resolver404:
                    resolved_name = None
                if resolved_name not in EXEMPT_PATH_NAMES:
                    return redirect("change_password")
        return self.get_response(request)
