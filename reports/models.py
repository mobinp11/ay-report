from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError
from accounts.models import User,Team
from django.core.validators import MinValueValidator, MaxValueValidator

class ClassType(models.Model):
    """نوع کلاس (فرانت‌اند، بک‌اند، وردپرس، ...)"""
    name = models.CharField(max_length=100, verbose_name="نام کلاس")
    code = models.CharField(max_length=50, unique=True, verbose_name="کد کلاس")
    color = models.CharField(max_length=20, default="#3b82f6", verbose_name="رنگ")
    icon = models.CharField(max_length=50, blank=True, null=True, verbose_name="آیکون")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "نوع کلاس"
        verbose_name_plural = "نوع کلاس‌ها"
        ordering = ['name']

    def __str__(self):
        return self.name


class TeacherProfile(models.Model):
    """پروفایل استاد - متصل به User"""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='teacher_profile'
    )
    specialty = models.CharField(max_length=200, verbose_name="تخصص")
    class_types = models.ManyToManyField(
        ClassType,
        related_name='teachers',
        verbose_name="کلاس‌های قابل تدریس"
    )
    is_available = models.BooleanField(default=True, verbose_name="در دسترس")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "پروفایل استاد"
        verbose_name_plural = "پروفایل‌های اساتید"
        ordering = ['user__full_name']

    def __str__(self):
        return f"استاد {self.user.full_name or self.user.employee_code}"


class Schedule(models.Model):
    """برنامه هفتگی کلاس‌ها"""
    
    DAY_CHOICES = (
        (0, 'شنبه'),
        (1, 'یکشنبه'),
        (2, 'دوشنبه'),
        (3, 'سه‌شنبه'),
        (4, 'چهارشنبه'),
        (5, 'پنج‌شنبه'),
        (6, 'جمعه'),
    )
    
    TIME_SLOTS = (
        ('10:30-12:00', '۱۰:۳۰ - ۱۲:۰۰'),
        ('12:30-14:00', '۱۲:۳۰ - ۱۴:۰۰'),
        ('14:30-16:00', '۱۴:۳۰ - ۱۶:۰۰'),
        ('16:30-18:00', '۱۶:۳۰ - ۱۸:۰۰'),
        ('18:00-19:30', '۱۸:۰۰ - ۱۹:۳۰'),
        ('19:30-21:00', '۱۹:۳۰ - ۲۱:۰۰'),
    )
    
    day = models.IntegerField(choices=DAY_CHOICES, verbose_name="روز هفته")
    time_slot = models.CharField(max_length=20, choices=TIME_SLOTS, verbose_name="بازه زمانی")
    class_type = models.ForeignKey(
        ClassType,
        on_delete=models.CASCADE,
        related_name='schedules',
        verbose_name="نوع کلاس"
    )
    teacher = models.ForeignKey(
        TeacherProfile,
        on_delete=models.CASCADE,
        related_name='schedules',
        verbose_name="استاد"
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='schedules',
        verbose_name="تیم مربوطه"
    )
    students = models.JSONField(
        default=list,
        blank=True,
        verbose_name="اسامی دانشجویان"
    )
    max_students = models.IntegerField(default=10, verbose_name="حداکثر دانشجو")
    current_students = models.IntegerField(default=0, verbose_name="تعداد دانشجویان فعلی")
    room = models.CharField(max_length=50, blank=True, null=True, verbose_name="اتاق/سالن")
    notes = models.TextField(blank=True, null=True, verbose_name="توضیحات")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_schedules',
        verbose_name="ایجاد کننده"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "برنامه هفتگی"
        verbose_name_plural = "برنامه‌های هفتگی"
        ordering = ['day', 'time_slot']

    def __str__(self):
        return f"{self.get_day_display()} - {self.get_time_slot_display()} - {self.class_type.name}"

    def get_day_display_fa(self):
        return dict(self.DAY_CHOICES)[self.day]

    def get_time_slot_display_fa(self):
        return dict(self.TIME_SLOTS)[self.time_slot]
    
    def get_class_color(self):
        return self.class_type.color
    
    def get_teacher_name(self):
        return self.teacher.user.full_name or self.teacher.user.employee_code 

class SessionReport(models.Model):
    STATUS_CHOICES = [
        ('برگزار شد', 'برگزار شد'),
        ('کنسل شد', 'کنسل شد'),
        ('جابجا شد', 'جابجا شد'),
        ('آنلاین', 'آنلاین'),
    ]

    TEACHER_CHOICES = [
        ('مهندس قهرمانی', 'مهندس قهرمانی'),
        (' جدیدی', 'مهندس جدیدی'),
        ('مهندس رضایی', 'مهندس رضایی'),
        ('مهندس ذریه', 'مهندس ذریه'),
        ('مهندس پرنیان', 'مهندس پرنیان'),     
        ('مهندس فرامرزی', 'مهندس فرامرزی'),
    ]

    COURSE_CHOICES = [
        ('فرانت اند', ' فرانت اند'),
        ('بک اند با جنگو', 'بک اند با جنگو'),
        ('بک اند با php', 'بک اند با php'),
        ('سئو', 'سئو'),
        (' وردپرس', 'وردپرس'), 
        ('هوش مصنوعی', 'هوش مصنوعی'), 
    ]

    # ===== اضافه کردن فیلد user =====
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        verbose_name='استاد',
        related_name='session_reports',
        null=True,  # برای سازگاری با داده‌های قبلی
        blank=True
    )

    teacher = models.CharField(max_length=100, choices=TEACHER_CHOICES, verbose_name='نام استاد')
    course = models.CharField(max_length=100, choices=COURSE_CHOICES, verbose_name='نام درس')
    session_number = models.PositiveIntegerField(verbose_name='شماره جلسه')
    date = models.CharField(max_length=20, verbose_name='تاریخ (شمسی)')
    start_time = models.TimeField(verbose_name='ساعت شروع')
    end_time = models.TimeField(verbose_name='ساعت پایان')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, verbose_name='وضعیت کلاس', default='برگزار شد')
    present_count = models.PositiveIntegerField(default=0, verbose_name='تعداد حاضرین')
    absent_count = models.PositiveIntegerField(default=0, verbose_name='تعداد غایبین')
    taught_topics = models.TextField(verbose_name='مباحث تدریس شده')
    next_topics = models.TextField(verbose_name='تکالیف و مباحث جلسه آینده')
    notes = models.TextField(blank=True, null=True, verbose_name='یادداشت‌های اضافه')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.teacher} - {self.course} - جلسه {self.session_number}"

    class Meta:
        verbose_name = 'گزارش جلسه'
        verbose_name_plural = 'گزارش‌های جلسات'
        ordering = ['-created_at']


class Student(models.Model):
    COURSE_CHOICES = [
        ('فرانت اند', ' فرانت اند'),
        ('بک اند با جنگو', 'بک اند با جنگو'),
        ('بک اند با php', 'بک اند با php'),
        ('سئو', 'سئو'),
        (' وردپرس', 'وردپرس'), 
        ('هوش مصنوعی', 'هوش مصنوعی'), 
    ]

    # ===== اضافه کردن فیلد user =====
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        verbose_name='استاد',
        related_name='students',
        null=True,
        blank=True
    )

    first_name = models.CharField(max_length=50, verbose_name='نام')
    last_name = models.CharField(max_length=50, verbose_name='نام خانوادگی')
    course = models.CharField(max_length=100, choices=COURSE_CHOICES, verbose_name='درس')
    grade = models.FloatField(
        verbose_name='نمره',
        validators=[MinValueValidator(0), MaxValueValidator(100)]  # ← تغییر به ۰ تا ۱۰۰
    )
    status = models.CharField(max_length=10, verbose_name='وضعیت', editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        self.status = 'قبول' if self.grade >= 75 else 'رد'
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.course}"

    class Meta:
        verbose_name = 'دانشجو'
        verbose_name_plural = 'دانشجویان'
        ordering = ['-created_at']

        
class DailyReport(models.Model):
    """
    مدل ثبت گزارش کار روزانه کاربران
    """

    class Status(models.TextChoices):
        PENDING = 'pending', 'در انتظار بررسی'
        APPROVED = 'approved', 'تایید شده'
        REJECTED = 'rejected', 'رد شده'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports',
        verbose_name='کاربر'
    )
    date = models.DateField(
        default=timezone.now,
        verbose_name='تاریخ گزارش'
    )
    title = models.CharField(
        max_length=200,
        verbose_name='عنوان فعالیت'
    )
    description = models.TextField(
        verbose_name='شرح عملکرد'
    )
    duration_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        verbose_name='مدت زمان (ساعت)'
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='وضعیت بررسی'
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_reports',
        verbose_name='بررسی‌کننده'
    )
    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='زمان بررسی'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ثبت'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین ویرایش'
    )

    class Meta:
        verbose_name = 'گزارش روزانه'
        verbose_name_plural = 'گزارشات روزانه'
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['user', 'date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.title} - {self.date} - {self.user.employee_code}"

    def clean(self):
        if self.duration_hours <= 0:
            raise ValidationError({'duration_hours': 'مدت زمان باید بیشتر از صفر باشد.'})
        if self.duration_hours > 24:
            raise ValidationError({'duration_hours': 'مدت زمان نمی‌تواند بیشتر از ۲۴ ساعت باشد.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def approve(self, reviewer):
        """تایید گزارش توسط سرتیم"""
        self.status = self.Status.APPROVED
        self.reviewed_by = reviewer
        self.reviewed_at = timezone.now()
        self.save()

    def reject(self, reviewer):
        """رد گزارش توسط سرتیم"""
        self.status = self.Status.REJECTED
        self.reviewed_by = reviewer
        self.reviewed_at = timezone.now()
        self.save()


class Attendance(models.Model):
    """
    مدل ثبت حضور و غیاب کاربران
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='attendances',
        verbose_name='کاربر'
    )
    date = models.DateField(
        default=timezone.now,
        verbose_name='تاریخ'
    )
    check_in = models.DateTimeField(
        verbose_name='زمان ورود'
    )
    check_out = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='زمان خروج'
    )
    work_duration = models.DurationField(
        null=True,
        blank=True,
        verbose_name='مدت زمان کار'
    )
    is_overtime = models.BooleanField(
        default=False,
        verbose_name='اضافه کار'
    )
    notes = models.TextField(
        blank=True,
        verbose_name='توضیحات'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ثبت'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین ویرایش'
    )

    class Meta:
        verbose_name = 'حضور و غیاب'
        verbose_name_plural = 'حضور و غیاب‌ها'
        ordering = ['-date', '-check_in']
        unique_together = ['user', 'date']  # هر کاربر در هر روز فقط یک ورود دارد
        indexes = [
            models.Index(fields=['user', 'date']),
        ]

    def __str__(self):
        return f"{self.user.employee_code} - {self.date}"

    def clean(self):
        if self.check_out and self.check_in >= self.check_out:
            raise ValidationError('زمان خروج باید بعد از زمان ورود باشد.')

    def save(self, *args, **kwargs):
        if self.check_in and self.check_out:
            self.work_duration = self.check_out - self.check_in
            # تشخیص اضافه کار (مثلاً بیشتر از ۸ ساعت)
            self.is_overtime = self.work_duration.total_seconds() > 8 * 3600
        self.full_clean()
        super().save(*args, **kwargs)


class TeamReportComment(models.Model):
    """
    مدل ثبت نظرات و بازخوردهای سرتیم روی گزارشات اعضای تیم
    """

    report = models.ForeignKey(
        DailyReport,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='گزارش'
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='report_comments',
        verbose_name='بررسی‌کننده'
    )
    comment = models.TextField(
        verbose_name='متن نظر'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='زمان ثبت نظر'
    )

    class Meta:
        verbose_name = 'نظر روی گزارش'
        verbose_name_plural = 'نظرات روی گزارشات'
        ordering = ['-created_at']

    def __str__(self):
        return f"Comment on {self.report} by {self.reviewer.employee_code}"


class ReportAttachment(models.Model):
    """
    مدل فایل‌های پیوست گزارشات (اختیاری)
    """

    report = models.ForeignKey(
        DailyReport,
        on_delete=models.CASCADE,
        related_name='attachments',
        verbose_name='گزارش'
    )
    file = models.FileField(
        upload_to='report_attachments/%Y/%m/%d/',
        verbose_name='فایل پیوست'
    )
    description = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='توضیحات فایل'
    )
    uploaded_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='زمان آپلود'
    )

    class Meta:
        verbose_name = 'پیوست گزارش'
        verbose_name_plural = 'پیوست‌های گزارشات'

    def __str__(self):
        return f"Attachment for {self.report}"


class AdminMessage(models.Model):
    """
    مدل ذخیره پیام‌های ارسال شده توسط ادمین به کاربران
    """
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages',
        verbose_name='فرستنده'
    )
    recipients = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='received_messages',
        verbose_name='گیرندگان'
    )
    subject = models.CharField(max_length=200, verbose_name='موضوع')
    body = models.TextField(verbose_name='متن پیام')
    sent_at = models.DateTimeField(auto_now_add=True, verbose_name='زمان ارسال')
    is_read = models.BooleanField(default=False, verbose_name='خوانده شده')

    class Meta:
        verbose_name = 'پیام ادمین'
        verbose_name_plural = 'پیام‌های ادمین'
        ordering = ['-sent_at']

    def __str__(self):
        return f"پیام از {self.sender.employee_code} - {self.subject}"