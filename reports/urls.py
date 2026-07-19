from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('check/', views.index, name='check'),
    path('schedule/', views.schedule_view, name='schedule'),
    path('schedule/save/', views.save_schedule, name='save_schedule'),
    path('schedule/data/', views.get_schedule_data, name='get_schedule_data'),

    # ===== جلسات =====
    path('session/create/', views.session_create, name='session_create'),
    path('session/delete/<int:pk>/', views.session_delete, name='session_delete'),
    path('session/detail/<int:pk>/', views.session_detail, name='session_detail'),
    path('session/search/', views.session_search, name='session_search'),

    # ===== دانشجویان =====
    path('student/create/', views.student_create, name='student_create'),
    path('student/delete/<int:pk>/', views.student_delete, name='student_delete'),
    path('student/update/<int:pk>/', views.student_update, name='student_update'),
    path('student/search/', views.student_search, name='student_search'),

    # ===== خروجی‌ها =====
    path('export/all/', views.export_all, name='export_all'),


    path('', views.reports_list, name='list'),
    path('create/', views.create_report, name='create'),

    path('<int:report_id>/edit/', views.edit_report, name='edit'),
    path('<int:report_id>/delete/', views.delete_report, name='delete'),
    path('<int:report_id>/detail/', views.report_detail, name='detail'),

    path('manage/', views.manage_reports, name='manage'),

    path('attendance/', views.manage_attendance, name='attendance'),
    path('check-in/', views.attendance_check_in, name='check_in'),
    path('check-out/', views.attendance_check_out, name='check_out'),
]
