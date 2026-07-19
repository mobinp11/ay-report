from functools import wraps
from django.core.exceptions import PermissionDenied

def team_leader_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')

        if not request.user.is_team_lead:
            raise PermissionDenied("شما دسترسی تیم لیدر ندارید")

        return view_func(request, *args, **kwargs)

    return wrapper  