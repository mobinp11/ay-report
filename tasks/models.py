from django.db import models
from django.conf import settings
from django.utils import timezone


class Task(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'در انتظار'
        IN_PROGRESS = 'in_progress', 'در حال انجام'
        DONE = 'done', 'انجام شده'
        BLOCKED = 'blocked', 'مسدود'

    class Priority(models.TextChoices):
        LOW = 'low', 'کم'
        MEDIUM = 'medium', 'متوسط'
        HIGH = 'high', 'بالا'
        URGENT = 'urgent', 'فوری'

    title = models.CharField(max_length=200, verbose_name='عنوان تسک')
    description = models.TextField(verbose_name='توضیحات', blank=True, default='')
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='assigned_tasks',
        verbose_name='اختصاص داده شده به'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_tasks',
        verbose_name='ایجاد شده توسط'
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='وضعیت'
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name='اولویت'
    )
    due_date = models.DateTimeField(verbose_name='تاریخ سررسید')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ تکمیل')

    class Meta:
        verbose_name = 'تسک'
        verbose_name_plural = 'تسک‌ها'
        ordering = ['-priority', 'due_date']

    def __str__(self):
        return self.title

    def mark_done(self):
        self.status = self.Status.DONE
        self.completed_at = timezone.now()
        self.save()


class TaskComment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    comment = models.TextField(verbose_name='متن نظر')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        verbose_name = 'نظر تسک'
        verbose_name_plural = 'نظرات تسک‌ها'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.task.title} - {self.user.employee_code}"