def role_flags(request):
    """Makes the logged-in user's role available to every template
    without each view having to pass it explicitly."""
    user = getattr(request, "user", None)
    profile = getattr(user, "profile", None) if user and user.is_authenticated else None
    return {
        "profile": profile,
        "is_employee": bool(profile and profile.is_employee),
        "is_technician": bool(profile and profile.is_technician),
        "is_admin_role": bool(profile and profile.is_admin_role),
    }
