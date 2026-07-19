# accounts/views.py

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.urls import reverse_lazy
from django.views.generic import FormView
from django.contrib.auth.forms import AuthenticationForm
from .forms import (
    UserProfileForm,
    CustomPasswordChangeForm,
    AvatarUploadForm,
    PreferencesForm
)
from .models import Profile, User

# ============== ویوهای احراز هویت ==============


class EmployeeLoginView(LoginView):
    """
    صفحه ورود کارمندان با کد پرسنلی
    """
    template_name = 'login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy('reports:dashboard')


def logout_view(request):
    logout(request)
    return render(request, 'login.html')


class EmployeePasswordChangeView(PasswordChangeView):
    """
    تغییر رمز عبور
    """
    template_name = 'password_change.html'
    success_url = reverse_lazy('accounts:password_change_done')


# ============== ویو تنظیمات ==============

@login_required
def settings_view(request):
    # دریافت یا ایجاد پروفایل کاربر
    profile, created = Profile.objects.get_or_create(user=request.user)

    # مقداردهی اولیه فرم‌ها
    profile_form = UserProfileForm(instance=request.user, user=request.user)
    password_form = CustomPasswordChangeForm(request.user)
    avatar_form = AvatarUploadForm(instance=profile)
    preferences_form = PreferencesForm(instance=profile)

    if request.method == 'POST':
        # 1. پردازش فرم پروفایل
        if 'profile_form' in request.POST:
            profile_form = UserProfileForm(
                request.POST,
                instance=request.user,
                user=request.user
            )
            if profile_form.is_valid():
                profile_form.save()
                messages.success(
                    request, 'اطلاعات پروفایل با موفقیت به‌روزرسانی شد.')
                return redirect('accounts:settings')
            else:
                messages.error(request, 'لطفاً خطاهای فرم را بررسی کنید.')
                # فرم‌های دیگر رو هم برای نمایش مجدد مقداردهی می‌کنیم
                password_form = CustomPasswordChangeForm(request.user)
                avatar_form = AvatarUploadForm(instance=profile)
                preferences_form = PreferencesForm(instance=profile)

        # 2. پردازش فرم رمز عبور
        elif 'password_form' in request.POST:
            password_form = CustomPasswordChangeForm(
                request.user, request.POST)
            if password_form.is_valid():
                password_form.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, 'رمز عبور شما با موفقیت تغییر یافت.')
                return redirect('accounts:settings')
            else:
                messages.error(
                    request, 'لطفاً خطاهای فرم رمز عبور را بررسی کنید.')
                # فرم‌های دیگر رو مقداردهی می‌کنیم
                profile_form = UserProfileForm(
                    instance=request.user, user=request.user)
                avatar_form = AvatarUploadForm(instance=profile)
                preferences_form = PreferencesForm(instance=profile)

        # 3. پردازش فرم آواتار
        elif 'avatar_form' in request.POST:
            avatar_form = AvatarUploadForm(
                request.POST, request.FILES, instance=profile)
            if avatar_form.is_valid():
                avatar_form.save()
                messages.success(
                    request, 'تصویر پروفایل با موفقیت به‌روزرسانی شد.')
                return redirect('accounts:settings')
            else:
                messages.error(
                    request, 'خطا در آپلود تصویر. لطفاً دوباره تلاش کنید.')
                # فرم‌های دیگر رو مقداردهی می‌کنیم
                profile_form = UserProfileForm(
                    instance=request.user, user=request.user)
                password_form = CustomPasswordChangeForm(request.user)
                preferences_form = PreferencesForm(instance=profile)

        # 4. پردازش فرم تنظیمات اعلان‌ها
        elif 'preferences_form' in request.POST:
            preferences_form = PreferencesForm(request.POST, instance=profile)
            if preferences_form.is_valid():
                preferences_form.save()
                messages.success(
                    request, 'تنظیمات اعلان‌ها با موفقیت ذخیره شد.')
                return redirect('accounts:settings')
            else:
                messages.error(request, 'خطا در ذخیره تنظیمات.')
                # فرم‌های دیگر رو مقداردهی می‌کنیم
                profile_form = UserProfileForm(
                    instance=request.user, user=request.user)
                password_form = CustomPasswordChangeForm(request.user)
                avatar_form = AvatarUploadForm(instance=profile)

    # ساخت context برای نمایش
    context = {
        'profile_form': profile_form,
        'password_form': password_form,
        'avatar_form': avatar_form,
        'preferences_form': preferences_form,
        'profile': profile,
    }
    return render(request, 'Settings.html', context)
