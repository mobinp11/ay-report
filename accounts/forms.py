# accounts/forms.py

from django import forms
from django.contrib.auth.forms import PasswordChangeForm
from .models import User, Profile, Team  # ← Team رو اضافه کنید

class UserProfileForm(forms.ModelForm):
    """
    فرم ویرایش اطلاعات کاربری
    """
    full_name = forms.CharField(
        max_length=120,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control bg-dark text-white border-secondary',
            'placeholder': 'نام و نام خانوادگی'
        }),
        label="نام کامل"
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={
            'class': 'form-control bg-dark text-white border-secondary',
            'placeholder': 'ایمیل سازمانی'
        }),
        label="نشانی ایمیل"
    )
    phone = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control bg-dark text-white border-secondary',
            'placeholder': 'شماره تلفن همراه'
        }),
        label="شماره تلفن همراه"
    )
    role = forms.ChoiceField(
        choices=[('employee', 'کارمند'), ('team_leader', 'سرتیم')],
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select bg-dark text-white border-secondary'
        }),
        label="نقش کاربری"
    )
    
    # ============== اضافه کردن فیلد تیم ==============
    team = forms.ModelChoiceField(
        queryset=Team.objects.all(),
        required=False,
        empty_label="بدون تیم",
        widget=forms.Select(attrs={
            'class': 'form-select bg-dark text-white border-secondary'
        }),
        label="تیم"
    )

    class Meta:
        model = User
        fields = ['full_name', 'email', 'role', 'team']  # ← team رو اضافه کنید

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # اگر پروفایل وجود داشت، شماره تلفن را از آن پر می‌کنیم
        if self.instance and hasattr(self.instance, 'profile'):
            self.fields['phone'].initial = self.instance.profile.phone
        
        # ============== مقداردهی اولیه فیلد تیم ==============
        if self.instance and self.instance.team:
            self.fields['team'].initial = self.instance.team
        
        # اگر کاربر سرتیم هست، فقط تیم خودش رو ببینه
        if self.instance and self.instance.is_team_lead and self.instance.team:
            self.fields['team'].queryset = Team.objects.filter(id=self.instance.team.id)
        
        # اگر کاربر ادمین یا سوپر یوزر هست، همه تیم‌ها رو ببینه
        elif self.instance and (self.instance.is_superuser or self.instance.is_staff):
            self.fields['team'].queryset = Team.objects.all()

    def save(self, commit=True):
        user = super().save(commit=False)
        
        # ============== ذخیره تیم ==============
        team = self.cleaned_data.get('team')
        user.team = team
        
        # اگر کاربر سرتیم هست و تیم انتخاب شده، اون رو به عنوان سرتیم تیم ثبت کن
        if team and user.is_team_lead:
            # اگر قبلاً سرتیم دیگری داشت، اون رو حذف کن
            old_lead = Team.objects.filter(team_lead=user).first()
            if old_lead and old_lead != team:
                old_lead.team_lead = None
                old_lead.save()
            
            # کاربر جدید رو به عنوان سرتیم تیم انتخاب شده ثبت کن
            team.team_lead = user
            team.save()
        
        if commit:
            user.save()
            
            # به‌روزرسانی یا ایجاد پروفایل
            profile, created = Profile.objects.get_or_create(user=user)
            profile.phone = self.cleaned_data.get('phone', '')
            profile.save()
            
        return user


class CustomPasswordChangeForm(PasswordChangeForm):
    """
    فرم تغییر رمز عبور با فیلدهای سفارشی
    """
    current_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control bg-dark text-white border-secondary',
            'placeholder': 'رمز عبور فعلی'
        }),
        label='رمز عبور فعلی'
    )
    new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control bg-dark text-white border-secondary',
            'placeholder': 'رمز عبور جدید'
        }),
        label='رمز عبور جدید'
    )
    confirm_new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control bg-dark text-white border-secondary',
            'placeholder': 'تکرار رمز عبور جدید'
        }),
        label='تکرار رمز عبور جدید'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # مخفی کردن فیلدهای پیش‌فرض
        self.fields['old_password'].widget = forms.HiddenInput()
        self.fields['new_password1'].widget = forms.HiddenInput()
        self.fields['new_password2'].widget = forms.HiddenInput()

    def clean(self):
        cleaned_data = super().clean()
        current_password = cleaned_data.get('current_password')
        new_password = cleaned_data.get('new_password')
        confirm_new_password = cleaned_data.get('confirm_new_password')

        # اعتبارسنجی تطابق رمزهای جدید
        if new_password and confirm_new_password and new_password != confirm_new_password:
            raise forms.ValidationError('رمز عبور جدید و تکرار آن مطابقت ندارند.')

        # تنظیم داده‌ها برای فرم والد
        if current_password:
            self.cleaned_data['old_password'] = current_password
        if new_password:
            self.cleaned_data['new_password1'] = new_password
        if confirm_new_password:
            self.cleaned_data['new_password2'] = confirm_new_password

        return cleaned_data


class AvatarUploadForm(forms.ModelForm):
    """
    فرم آپلود تصویر پروفایل
    """
    class Meta:
        model = Profile
        fields = ['avatar']
        widgets = {
            'avatar': forms.FileInput(attrs={
                'class': 'd-none',
                'accept': 'image/*'
            })
        }


class PreferencesForm(forms.ModelForm):
    """
    فرم تنظیمات اعلان‌ها
    """
    class Meta:
        model = Profile
        fields = ['notify_tasks', 'notify_reports', 'notify_login']
        widgets = {
            'notify_tasks': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notify_reports': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notify_login': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }