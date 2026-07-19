# reports/decorators.py
from django.core.exceptions import PermissionDenied
from functools import wraps

def team_lead_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_team_lead:
            return view_func(request, *args, **kwargs)
        raise PermissionDenied 
    return _wrapped_view
