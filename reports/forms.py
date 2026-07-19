from django import forms
from .models import DailyReport, Attendance, TeamReportComment, ReportAttachment, AdminMessage, SessionReport, Student


class SessionReportForm(forms.ModelForm):
    class Meta:
        model = SessionReport
        fields = [
            'course', 'session_number', 'date',
            'start_time', 'end_time', 'status',
            'present_count', 'absent_count',
            'taught_topics', 'next_topics', 'notes'
        ]
        widgets = {
            'date': forms.TextInput(attrs={
                'class': 'form-input form-input-date',
            }),
            'start_time': forms.TimeInput(attrs={
                'class': 'form-input',
                'type': 'time'
            }),
            'end_time': forms.TimeInput(attrs={
                'class': 'form-input',
                'type': 'time'
            }),
            'taught_topics': forms.Textarea(attrs={
                'class': 'form-textarea',
                'rows': 3,
                'placeholder': 'با جزئیات توضیح دهید: چه مباحثی تدریس شد؟ تا کجا پیش رفتید؟'
            }),
            'next_topics': forms.Textarea(attrs={
                'class': 'form-textarea',
                'rows': 3,
                'placeholder': 'تکالیف تعیین شده و مباحث جلسه بعد...'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-textarea',
                'rows': 2,
                'placeholder': 'هر نکته مهم دیگر...'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # تنظیم choices برای فیلد course
        self.fields['course'].widget.choices = [
            ('', 'انتخاب درس...'),
            ('فرانت اند', ' فرانت اند'),
            ('بک اند با جنگو', 'بک اند با جنگو'),
            ('بک اند با php', 'بک اند با php'),
            ('سئو', 'سئو'),
            (' وردپرس', 'وردپرس'), 
            ('هوش مصنوعی', 'هوش مصنوعی'),          
        ]
        
        # تنظیم کلاس‌های فیلدها
        for field_name, field in self.fields.items():
            if 'class' in field.widget.attrs:
                field.widget.attrs['class'] += ' form-input'
            else:
                field.widget.attrs['class'] = 'form-input'
        
        # تنظیم کلاس‌های خاص برای فیلدهای موجود
        if 'course' in self.fields:
            self.fields['course'].widget.attrs['class'] = 'form-select'
        if 'status' in self.fields:
            self.fields['status'].widget.attrs['class'] = 'form-select'

class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['first_name', 'last_name', 'course', 'grade']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'نام'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'نام خانوادگی'
            }),
            'course': forms.Select(attrs={
                'class': 'form-select'
            }),
            'grade': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': 'نمره',
                'step': '0.5',
                'min': '0',
                'max': '100'
            }),
        }


class DailyReportForm(forms.ModelForm):
    """
    فرم ثبت گزارش کار روزانه
    """
    class Meta:
        model = DailyReport
        fields = ['date', 'title', 'description', 'duration_hours']
        widgets = {
            'date': forms.DateInput(
                attrs={
                    'class': 'form-control form-control-custom',
                    'type': 'date',  # ← تغییر به date
                }
            ),
            'title': forms.TextInput(
                attrs={
                    'class': 'form-control form-control-custom',
                    'placeholder': 'مثال: پیاده‌سازی صفحه لاگین'
                }
            ),
            'description': forms.Textarea(
                attrs={
                    'class': 'form-control form-control-custom',
                    'rows': 4,
                    'placeholder': 'شرح کارهایی که امروز انجام داده‌اید را بنویسید...'
                }
            ),
            'duration_hours': forms.NumberInput(
                attrs={
                    'class': 'form-control form-control-custom',
                    'placeholder': '۶.۰',
                    'step': '0.5',
                    'min': '0.5',
                    'max': '24'
                }
            ),
        }
        labels = {
            'date': 'تاریخ فعالیت',
            'title': 'عنوان فعالیت',
            'description': 'توضیحات تکمیلی و عملکرد',
            'duration_hours': 'مدت زمان (ساعت)',
        }

    def clean_duration_hours(self):
        duration = self.cleaned_data.get('duration_hours')
        if duration <= 0:
            raise forms.ValidationError('مدت زمان باید بیشتر از صفر باشد.')
        if duration > 24:
            raise forms.ValidationError('مدت زمان نمی‌تواند بیشتر از ۲۴ ساعت باشد.')
        return duration


class AttendanceForm(forms.ModelForm):
    """
    فرم ثبت حضور و غیاب
    """
    class Meta:
        model = Attendance
        fields = ['date', 'check_in', 'check_out', 'notes']
        widgets = {
            'date': forms.DateInput(
                attrs={
                    'class': 'form-control form-control-custom',
                    'type': 'text',
                    'placeholder': '۱۴۰۵/۰۳/۱۸'
                }
            ),
            'check_in': forms.DateTimeInput(
                attrs={
                    'class': 'form-control form-control-custom',
                    'type': 'datetime-local'
                }
            ),
            'check_out': forms.DateTimeInput(
                attrs={
                    'class': 'form-control form-control-custom',
                    'type': 'datetime-local'
                }
            ),
            'notes': forms.Textarea(
                attrs={
                    'class': 'form-control form-control-custom',
                    'rows': 2,
                    'placeholder': 'توضیحات اضافی...'
                }
            ),
        }


class TeamReportCommentForm(forms.ModelForm):
    """
    فرم ثبت نظر روی گزارشات تیمی
    """
    class Meta:
        model = TeamReportComment
        fields = ['comment']
        widgets = {
            'comment': forms.Textarea(
                attrs={
                    'class': 'form-control form-control-custom',
                    'rows': 3,
                    'placeholder': 'نظر خود را درباره این گزارش بنویسید...'
                }
            ),
        }


class ReportAttachmentForm(forms.ModelForm):
    """
    فرم آپلود فایل پیوست برای گزارش
    """
    class Meta:
        model = ReportAttachment
        fields = ['file', 'description']
        widgets = {
            'file': forms.ClearableFileInput(
                attrs={
                    'class': 'form-control form-control-custom',
                    'accept': '.pdf,.doc,.docx,.jpg,.jpeg,.png'
                }
            ),
            'description': forms.TextInput(
                attrs={
                    'class': 'form-control form-control-custom',
                    'placeholder': 'توضیحات فایل (اختیاری)'
                }
            ),
        }


class AdminMessageForm(forms.ModelForm):
    """
    فرم ارسال پیام ادمین به کاربران
    """
    recipients = forms.ModelMultipleChoiceField(
        queryset=None,  # در __init__ مقداردهی می‌شود
        widget=forms.SelectMultiple(
            attrs={
                'class': 'form-control form-control-custom',
                'style': 'height: 150px;'
            }
        ),
        label='گیرندگان'
    )

    class Meta:
        model = AdminMessage
        fields = ['subject', 'body', 'recipients']
        widgets = {
            'subject': forms.TextInput(
                attrs={
                    'class': 'form-control form-control-custom',
                    'placeholder': 'موضوع پیام'
                }
            ),
            'body': forms.Textarea(
                attrs={
                    'class': 'form-control form-control-custom',
                    'rows': 5,
                    'placeholder': 'متن پیام را وارد کنید...'
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        from django.conf import settings
        from accounts.models import User
        
        # فقط کاربران عادی را نمایش بده (ادمین‌ها و سرتیم‌ها را نمایش نده)
        if user and user.is_superuser:
            # ادمین می‌تواند به همه کاربران پیام بدهد
            self.fields['recipients'].queryset = User.objects.filter(is_active=True)
        elif user and user.is_team_lead:
            # سرتیم فقط به اعضای تیم خود پیام بدهد
            self.fields['recipients'].queryset = User.objects.filter(
                team=user.team,
                is_active=True
            ).exclude(id=user.id)
        else:
            # کاربر عادی نمی‌تواند پیام بفرستد
            self.fields['recipients'].queryset = User.objects.none()
class ReportFilterForm(forms.Form):
    """
    فرم فیلتر کردن گزارشات
    """
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(
            attrs={
                'class': 'form-control form-control-custom',
                'type': 'text',
                'placeholder': 'از تاریخ'
            }
        ),
        label='از تاریخ'
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(
            attrs={
                'class': 'form-control form-control-custom',
                'type': 'text',
                'placeholder': 'تا تاریخ'
            }
        ),
        label='تا تاریخ'
    )
    status = forms.ChoiceField(
        required=False,
        choices=[('', 'همه')] + list(DailyReport.Status.choices),
        widget=forms.Select(
            attrs={
                'class': 'form-control form-control-custom'
            }
        ),
        label='وضعیت'
    )
    user = forms.ModelChoiceField(
        required=False,
        queryset=None,  # در __init__ مقداردهی می‌شود
        widget=forms.Select(
            attrs={
                'class': 'form-control form-control-custom'
            }
        ),
        label='کاربر'
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                'class': 'form-control form-control-custom',
                'placeholder': 'جستجو در عنوان یا توضیحات...'
            }
        ),
        label='جستجو'
    )

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if user:
            from accounts.models import User
            if user.is_team_lead:
                # سرتیم: فقط اعضای تیم خود را ببیند
                self.fields['user'].queryset = User.objects.filter(
                    team=user.team,
                    is_active=True
                )
            elif user.is_superuser:
                # ادمین: همه کاربران را ببیند
                self.fields['user'].queryset = User.objects.filter(is_active=True)
            else:
                # کاربر عادی: فقط خودش را ببیند
                self.fields['user'].queryset = User.objects.filter(id=user.id)
                self.fields['user'].initial = user.id
                self.fields['user'].widget.attrs['disabled'] = True