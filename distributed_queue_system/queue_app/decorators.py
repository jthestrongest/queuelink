from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def role_required(role):
    """Allow a view only for the selected role: customer, staff, or admin."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            user = request.user

            if role == "admin":
                allowed = user.is_superuser
            elif role == "staff":
                allowed = user.is_staff and not user.is_superuser
            else:
                allowed = not user.is_staff and not user.is_superuser

            if not allowed:
                raise PermissionDenied(
                    "Your account does not have permission to open this page."
                )

            return view_func(request, *args, **kwargs)

        return wrapped_view

    return decorator
