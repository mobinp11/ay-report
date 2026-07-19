from django.contrib import admin
from django.contrib import messages
from .models import DailyReport, Attendance, TeamReportComment, ReportAttachment, AdminMessage, SessionReport, Student,ClassType, TeacherProfile, Schedule
from .forms import DailyReportForm, AttendanceForm, TeamReportCommentForm, ReportAttachmentForm, AdminMessageForm

@admin.register(ClassType)
class ClassTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'color', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name', 'code']

@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'specialty', 'is_available']
    list_filter = ['is_available']
    search_fields = ['user__full_name', 'user__employee_code']

@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ['get_day_display', 'get_time_slot_display', 'class_type', 'teacher', 'room', 'is_active']
    list_filter = ['day', 'time_slot', 'is_active']
    search_fields = ['class_type__name', 'teacher__user__full_name']

@admin.register(SessionReport)
class SessionReportAdmin(admin.ModelAdmin):
    list_display = ['teacher', 'course', 'session_number', 'date', 'status', 'present_count']
    list_filter = ['status', 'course', 'teacher']
    search_fields = ['teacher', 'course', 'taught_topics']
    ordering = ['-created_at']


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['first_name', 'last_name', 'course', 'grade', 'status']
    list_filter = ['course', 'status']
    search_fields = ['first_name', 'last_name', 'course']
    ordering = ['-created_at']

@admin.action(description='ارسال پیام به کاربران انتخاب شده')
def send_message_to_selected_users(modeladmin, request, queryset):
    """
    اکشن برای ارسال پیام به چند کاربر از طریق پنل ادمین
    """
    if queryset.count() == 0:
        messages.warning(request, 'هیچ کاربری انتخاب نشده است.')
        return
    
    # در اینجا می‌توانید یک پیام جدید ایجاد کنید
    # برای سادگی، فقط یک پیام موفقیت نشان می‌دهیم
    user_list = ", ".join([str(user) for user in queryset])
    messages.success(request, f'پیام به کاربران {user_list} ارسال شد.')
    # در عمل، باید یک AdminMessage ایجاد کنید و recipients را تنظیم کنید


@admin.register(DailyReport)
class DailyReportAdmin(admin.ModelAdmin):
    form = DailyReportForm
    list_display = ('title', 'user', 'date', 'duration_hours', 'status', 'reviewed_by', 'created_at')
    list_filter = ('status', 'date', 'user__team')
    search_fields = ('title', 'description', 'user__employee_code', 'user__full_name')
    actions = [send_message_to_selected_users]
    readonly_fields = ('created_at', 'updated_at', 'reviewed_at')
    fieldsets = (
        (None, {
            'fields': ('user', 'date', 'title', 'description', 'duration_hours')
        }),
        ('وضعیت بررسی', {
            'fields': ('status', 'reviewed_by', 'reviewed_at'),
            'classes': ('collapse',)
        }),
        ('زمان‌ها', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    form = AttendanceForm
    list_display = ('user', 'date', 'check_in', 'check_out', 'work_duration', 'is_overtime')
    list_filter = ('date', 'is_overtime', 'user__team')
    search_fields = ('user__employee_code', 'user__full_name')
    readonly_fields = ('work_duration', 'is_overtime', 'created_at', 'updated_at')


@admin.register(TeamReportComment)
class TeamReportCommentAdmin(admin.ModelAdmin):
    form = TeamReportCommentForm
    list_display = ('report', 'reviewer', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('comment', 'reviewer__employee_code')


@admin.register(ReportAttachment)
class ReportAttachmentAdmin(admin.ModelAdmin):
    form = ReportAttachmentForm
    list_display = ('report', 'description', 'uploaded_at')
    list_filter = ('uploaded_at',)


@admin.register(AdminMessage)
class AdminMessageAdmin(admin.ModelAdmin):
    form = AdminMessageForm
    list_display = ('subject', 'sender', 'sent_at', 'is_read')
    list_filter = ('is_read', 'sent_at')
    search_fields = ('subject', 'body', 'sender__employee_code')
    filter_horizontal = ('recipients',)