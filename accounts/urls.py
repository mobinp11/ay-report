from django.urls import path
from .views import EmployeeLoginView, logout_view, EmployeePasswordChangeView, settings_view
from django.contrib.auth.views import PasswordChangeDoneView

app_name = 'accounts'

urlpatterns = [
    path("login/", EmployeeLoginView.as_view(), name="login"),
    path("logout/", logout_view, name="logout"),
    path("password/change/", EmployeePasswordChangeView.as_view(),
         name="password_change"),
    path("password/change/done/", PasswordChangeDoneView.as_view(
        template_name="accounts/password_change_done.html"
    ), name="password_change_done"),
    path("settings/", settings_view, name="settings"),
]
