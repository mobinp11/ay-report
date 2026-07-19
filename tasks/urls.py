from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    path('', views.task_list, name='list'),
    path('create/', views.task_create, name='create'),
    path('<int:task_id>/', views.task_detail, name='detail'),
    path('<int:task_id>/edit/', views.task_edit, name='edit'),
    path('<int:task_id>/delete/', views.task_delete, name='delete'),
    path('<int:task_id>/change-status/', views.task_change_status, name='change_status'),
    path('team/', views.team_tasks, name='team'),
]