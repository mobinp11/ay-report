from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    # redirect home
    path('', lambda request: redirect('reports:dashboard')),

    # apps
    path('reports/', include('reports.urls')),
    path('tasks/', include('tasks.urls')),
    path('accounts/', include('accounts.urls')),

    # auth
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)