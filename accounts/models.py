from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

def validate_avatar_size(value):
    # حداکثر حجم ۲ مگابایت
    filesize = value.size
    if filesize > 2 * 1024 * 1024:
        raise ValidationError("حداکثر حجم تصویر ۲ مگابایت است.")


class Team(models.Model):
    """
    مدل تیم: هر تیم یک نام دارد و یک سرتیم (team_lead) که یک کاربر از نوع سرتیم است.
    """
    name = models.CharField(max_length=100, verbose_name="نام تیم")
    team_lead = models.OneToOneField(
        'User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='leading_team',
        verbose_name="سرتیم",
        limit_choices_to={'is_team_lead': True}
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "تیم"
        verbose_name_plural = "تیم‌ها"

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    """
    مدیریت کاربر سفارشی با employee_code به عنوان شناسه.
    """
    use_in_migrations = True

    def _create_user(self, employee_code, password=None, **extra_fields):
        if not employee_code:
            raise ValueError("کد پرسنلی الزامی است.")
        user = self.model(employee_code=employee_code, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, employee_code=None, password=None, **extra_fields):
        return self._create_user(employee_code, password, **extra_fields)

    def create_superuser(self, employee_code=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError("Superuser must have is_staff=True.")

        if extra_fields.get('is_superuser') is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self._create_user(employee_code, password, **extra_fields)


class User(AbstractUser):
    """
    مدل کاربر سفارشی با کد پرسنلی به عنوان شناسه اصلی.
    """
    username = None  # حذف فیلد username
    employee_code = models.CharField(max_length=20, unique=True, verbose_name="کد پرسنلی")
    full_name = models.CharField(max_length=120, blank=True, verbose_name="نام کامل")
    # نقش‌ها: با استفاده از is_team_lead مشخص می‌شود، اما role را برای انعطاف بیشتر نگه می‌داریم
    role = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        choices=[('employee', 'کارمند'), ('team_leader', 'سرتیم')],
        verbose_name="نقش"
    )
    is_team_lead = models.BooleanField(default=False, verbose_name="سرتیم؟")
    team = models.ForeignKey(
        Team,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='members',
        verbose_name="تیم"
    )

    email = models.EmailField(blank=True, null=True, verbose_name="ایمیل")  

    USERNAME_FIELD = "employee_code"
    REQUIRED_FIELDS = []  # برای سوپر یوزر فقط کد پرسنلی و رمز کافی است

    objects = UserManager()

    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربران"
        ordering = ['employee_code']

    def __str__(self):
        return f"{self.full_name or self.employee_code} ({self.employee_code})"

    def save(self, *args, **kwargs):
        # همگام‌سازی role با is_team_lead
        if self.is_team_lead:
            self.role = 'team_leader'
        elif not self.is_team_lead and self.role == 'team_leader':
            self.role = 'employee'
        super().save(*args, **kwargs)


class Profile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="کاربر"
    )
    # حذف email از اینجا چون در User مدل داریم
    # email = models.EmailField(...)  # حذف شود
    
    phone = models.CharField(
        max_length=15,  # افزایش به 15 رقم
        blank=True,
        null=True,
        verbose_name="شماره تلفن همراه"
    )
    avatar = models.ImageField(
        upload_to="avatars/",
        null=True,
        blank=True,
        validators=[
            FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png"]),
            validate_avatar_size,
        ],
        verbose_name="تصویر کاربری"
    )
    bio = models.TextField(blank=True, verbose_name="بیوگرافی")
    
    # فیلدهای تنظیمات اعلان‌ها (Preferences)
    notify_tasks = models.BooleanField(default=True, verbose_name="اعلان تسک‌های جدید")
    notify_reports = models.BooleanField(default=False, verbose_name="اعلان تایید/رد گزارش‌ها")
    notify_login = models.BooleanField(default=True, verbose_name="هشدار امنیتی ورود")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "پروفایل کاربر"
        verbose_name_plural = "پروفایل‌های کاربران"

    def __str__(self):
        return f"پروفایل {self.user.full_name or self.user.employee_code}"