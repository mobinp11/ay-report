from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q, Avg
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import DailyReport, Attendance, TeamReportComment, SessionReport, Student, Schedule, ClassType, TeacherProfile
from .forms import DailyReportForm, ReportFilterForm, AttendanceForm, TeamReportCommentForm, SessionReportForm, StudentForm
from accounts.decorators import team_leader_required
import json
from tasks.models import Task
from datetime import datetime


def is_secretary(user):
    return user.is_authenticated and user.employee_code == 'Mohy' or user.employee_code == 'kamyar'


def is_teacher(user):
    """بررسی اینکه کاربر استاد باشد"""
    return user.is_authenticated and hasattr(user, 'teacher_profile')


@login_required
def schedule_view(request):
    is_secretary_user = is_secretary(request.user)
    is_teacher_user = is_teacher(request.user)

    schedules = Schedule.objects.filter(is_active=True).select_related(
        'class_type', 'teacher', 'teacher__user'
    ).order_by('day', 'time_slot')

    days = range(7)
    time_slots = ['10:30-12:00', '12:30-14:00', '14:30-16:00',
                  '16:30-18:00', '18:00-19:30', '19:30-21:00']
    day_names = ['شنبه', 'یکشنبه', 'دوشنبه',
                 'سه‌شنبه', 'چهارشنبه', 'پنج‌شنبه', 'جمعه']
    time_labels = ['۱۰:۳۰ - ۱۲:۰۰', '۱۲:۳۰ - ۱۴:۰۰', '۱۴:۳۰ - ۱۶:۰۰',
                   '۱۶:۳۰ - ۱۸:۰۰', '۱۸:۰۰ - ۱۹:۳۰', '۱۹:۳۰ - ۲۱:۰۰']

    # ساخت دیکشنری برای جاوااسکریپت
    schedule_dict = {}
    for schedule in schedules:
        key = f"{schedule.day}_{schedule.time_slot}"
        if key not in schedule_dict:
            schedule_dict[key] = []
        schedule_dict[key].append({
            'id': schedule.id,
            'class_id': schedule.class_type.id,
            'class_code': schedule.class_type.code,
            'class_name': schedule.class_type.name,
            'class_color': schedule.class_type.color,
            'teacher_id': schedule.teacher.id,
            'teacher_name': schedule.get_teacher_name(),
            'room': schedule.room or '',
            'students': schedule.students or [],  # ✅ اضافه کردن دانشجویان
        })

    context = {
        'schedule_json': json.dumps(schedule_dict),
        'days': days,
        'time_slots': list(zip(time_slots, time_labels)),
        'time_labels': time_labels,
        'day_names': day_names,
        'is_secretary': is_secretary_user,
        'is_teacher': is_teacher_user,
        'teachers': TeacherProfile.objects.filter(is_available=True).select_related('user'),
        'class_types': ClassType.objects.filter(is_active=True),
        'user_employee_code': request.user.employee_code,
    }
    return render(request, 'schedule.html', context)


@login_required
@csrf_exempt
def save_schedule(request):
    if request.user.employee_code != 'Mohy' and request.user.employee_code != 'kamyar':
        return JsonResponse({
            'status': 'error',
            'message': 'شما دسترسی لازم برای این عملیات را ندارید.'
        }, status=403)

    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)

    try:
        data = json.loads(request.body)
        schedule_data = data.get('schedule', [])
        items_to_delete = data.get('delete', [])

        deleted_count = 0
        if items_to_delete:
            for item_id in items_to_delete:
                try:
                    schedule = Schedule.objects.filter(
                        id=item_id, is_active=True).first()
                    if schedule:
                        schedule.is_active = False
                        schedule.save()
                        deleted_count += 1
                except Exception as e:
                    print(f"Error deleting schedule {item_id}: {e}")

            if not schedule_data:
                return JsonResponse({
                    'status': 'success',
                    'message': f'{deleted_count} کلاس با موفقیت حذف شد.',
                    'deleted': deleted_count
                })

        created_count = 0
        updated_count = 0
        skipped_count = 0
        created_ids = {}  # ✅ برای نگهداری idهای جدید

        for item in schedule_data:
            day = int(item.get('day'))
            time_slot = item.get('time_slot')
            class_type_id = item.get('class_type')
            teacher_id = item.get('teacher')
            students = item.get('students', [])
            temp_id = item.get('id')

            if not all([day is not None, time_slot, class_type_id, teacher_id]):
                skipped_count += 1
                continue

            try:
                class_type = ClassType.objects.get(id=class_type_id)
                teacher = TeacherProfile.objects.get(id=teacher_id)

                # اگر id وجود دارد و عددی است (از دیتابیس)
                if temp_id and not str(temp_id).startswith('new_') and not str(temp_id).startswith('sample_') and isinstance(temp_id, int):
                    existing = Schedule.objects.filter(id=temp_id).first()
                    if existing:
                        existing.class_type = class_type
                        existing.teacher = teacher
                        existing.students = students
                        existing.is_active = True
                        existing.created_by = request.user
                        existing.save()
                        updated_count += 1
                        # ✅ ذخیره id واقعی
                        created_ids[temp_id] = existing.id
                        continue

                # بررسی وجود رکورد مشابه
                existing = Schedule.objects.filter(
                    day=day,
                    time_slot=time_slot,
                    teacher=teacher,
                    is_active=True
                ).first()

                if existing:
                    existing.class_type = class_type
                    existing.created_by = request.user
                    existing.students = students
                    existing.is_active = True
                    existing.save()
                    updated_count += 1
                    # ✅ ذخیره id واقعی
                    if temp_id:
                        created_ids[temp_id] = existing.id
                else:
                    new_schedule = Schedule.objects.create(
                        day=day,
                        time_slot=time_slot,
                        class_type=class_type,
                        teacher=teacher,
                        created_by=request.user,
                        is_active=True,
                        students=students
                    )
                    created_count += 1
                    # ✅ ذخیره id واقعی
                    if temp_id:
                        created_ids[temp_id] = new_schedule.id

            except (ClassType.DoesNotExist, TeacherProfile.DoesNotExist):
                skipped_count += 1
                continue

        return JsonResponse({
            'status': 'success',
            'message': f'{created_count} کلاس جدید ایجاد، {updated_count} کلاس به‌روزرسانی و {deleted_count} کلاس حذف شد.',
            'created': created_count,
            'updated': updated_count,
            'deleted': deleted_count,
            'skipped': skipped_count,
            'created_ids': created_ids  # ✅ ارسال idهای جدید
        })

    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'داده‌های نامعتبر'}, status=400)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@login_required
def get_schedule_data(request):
    """دریافت داده‌های برنامه برای نمایش در جدول (API)"""
    schedules = Schedule.objects.filter(is_active=True).select_related(
        'class_type', 'teacher', 'teacher__user'
    )

    data = []
    for schedule in schedules:
        data.append({
            'id': schedule.id,
            'day': schedule.day,
            'time_slot': schedule.time_slot,
            'class_type_id': schedule.class_type.id,
            'class_type_name': schedule.class_type.name,
            'class_type_code': schedule.class_type.code,
            'class_color': schedule.class_type.color,
            'teacher_id': schedule.teacher.id,
            'teacher_name': schedule.get_teacher_name(),
            'room': schedule.room or '',
            'max_students': schedule.max_students,
            'current_students': schedule.current_students,
        })

    return JsonResponse({'schedules': data})


@login_required
def dashboard(request):
    user = request.user

    # آمار گزارشات کاربر
    total_reports = DailyReport.objects.filter(user=user).count()
    pending_reports = DailyReport.objects.filter(
        user=user, status='pending').count()
    approved_reports = DailyReport.objects.filter(
        user=user, status='approved').count()
    rejected_reports = DailyReport.objects.filter(
        user=user, status='rejected').count()
    recent_reports = DailyReport.objects.filter(
        user=user).order_by('-date')[:5]

    # ✅ تسک‌های جاری کاربر
    user_tasks = Task.objects.filter(
        Q(assigned_to=user) | Q(created_by=user)
    ).exclude(status='done').order_by('-created_at')

    user_tasks_count = user_tasks.count()

    # آمار تیم برای سرتیم‌ها
    team_stats = None
    if user.is_team_lead and user.team:
        team_members = user.team.members.all()
        team_reports = DailyReport.objects.filter(user__in=team_members)
        team_stats = {
            'total': team_reports.count(),
            'pending': team_reports.filter(status='pending').count(),
            'approved': team_reports.filter(status='approved').count(),
            'rejected': team_reports.filter(status='rejected').count(),
            'members_count': team_members.count(),
        }

    context = {
        'total_reports': total_reports,
        'pending_reports': pending_reports,
        'approved_reports': approved_reports,
        'rejected_reports': rejected_reports,
        'recent_reports': recent_reports,
        'team_stats': team_stats,
        'user_tasks': user_tasks,        # ✅ اضافه شد
        'user_tasks_count': user_tasks_count,  # ✅ اضافه شد

    }
    return render(request, 'index.html', context)


@login_required
def reports_list(request):
    """
    نمایش لیست گزارشات با دسترسی‌های مختلف
    """
    user = request.user

    # اگر کاربر سرتیم است، همه گزارش‌ها رو ببین
    if user.is_team_lead:
        reports = DailyReport.objects.all().select_related(
            'user').order_by('-date', '-created_at')
    else:
        # کاربر عادی: فقط گزارش‌های خودش
        reports = DailyReport.objects.filter(user=user).select_related(
            'user').order_by('-date', '-created_at')

    # فیلتر بر اساس وضعیت
    status = request.GET.get('status')
    if status:
        reports = reports.filter(status=status)

    # فیلتر بر اساس تاریخ
    date_from = request.GET.get('date_from')
    if date_from:
        reports = reports.filter(date__gte=date_from)

    date_to = request.GET.get('date_to')
    if date_to:
        reports = reports.filter(date__lte=date_to)

    # صفحه‌بندی
    paginator = Paginator(reports, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
    }
    return render(request, 'Reports.html', context)


@login_required
def create_report(request):
    """
    ایجاد گزارش کار جدید
    """
    if request.method == 'POST':
        # چاپ داده‌های دریافتی برای دیباگ
        print("POST data:", request.POST)

        form = DailyReportForm(request.POST)

        # چاپ خطاهای فرم اگر وجود داشته باشد
        if not form.is_valid():
            print("Form errors:", form.errors)

            error_messages = []
            for field, errors in form.errors.items():
                for error in errors:
                    error_messages.append(f'{field}: {error}')
            messages.error(
                request,
                f'❌ خطا در ثبت گزارش: {" | ".join(error_messages)}'
            )
            return redirect('reports:list')

        # اگر فرم معتبر است
        report = form.save(commit=False)
        report.user = request.user
        report.status = DailyReport.Status.PENDING
        report.save()

        messages.success(
            request,
            f'✅ گزارش کار "{report.title}" با موفقیت ثبت شد و منتظر بررسی است.'
        )
        return redirect('reports:list')

    return redirect('reports:list')


@login_required
@team_leader_required
def report_detail(request, report_id):
    """
    نمایش جزئیات یک گزارش
    """
    report = get_object_or_404(DailyReport, id=report_id)

    # اگر کاربر سرتیم است، همه گزارشات را ببیند
    if not request.user.is_team_lead:
        # کاربر عادی فقط گزارشات خودش را می‌بیند
        if report.user != request.user:
            messages.error(request, 'شما دسترسی به این گزارش را ندارید.')
            return redirect('reports:list')

    comments = report.comments.all().order_by('-created_at')

    if request.method == 'POST':
        comment_form = TeamReportCommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.report = report
            comment.reviewer = request.user
            comment.save()
            messages.success(request, 'نظر شما با موفقیت ثبت شد.')
            return redirect('reports:detail', report_id=report.id)
    else:
        comment_form = TeamReportCommentForm()

    context = {
        'report': report,
        'comments': comments,
        'comment_form': comment_form,
    }
    return render(request, 'ReportDetail.html', context)


@login_required
def edit_report(request, report_id):
    """
    ویرایش گزارش (فقط در صورت در انتظار بودن)
    """
    report = get_object_or_404(DailyReport, id=report_id, user=request.user)

    # فقط گزارشات در انتظار قابل ویرایش هستند
    if report.status != 'pending':
        messages.warning(request, 'این گزارش قابل ویرایش نیست.')
        return redirect('reports:list')

    if request.method == 'POST':
        form = DailyReportForm(request.POST, instance=report)
        if form.is_valid():
            form.save()
            messages.success(request, 'گزارش با موفقیت ویرایش شد.')
            return redirect('reports:list')
    else:
        form = DailyReportForm(instance=report)

    # برای ویرایش، به صفحه Reports.html با فرم پر شده برمی‌گردیم
    return render(request, 'Reports.html', {'form': form, 'edit_report': report})


@login_required
def delete_report(request, report_id):
    """
    حذف گزارش (فقط در صورت در انتظار بودن)
    """
    report = get_object_or_404(DailyReport, id=report_id, user=request.user)

    if report.status != 'pending':
        messages.warning(request, 'این گزارش قابل حذف نیست.')
        return redirect('reports:list')

    if request.method == 'POST':
        report.delete()
        messages.success(request, 'گزارش با موفقیت حذف شد.')
        return redirect('reports:list')

    return render(request, 'Reports.html', {'delete_report': report})


@login_required
@team_leader_required
def manage_reports(request):
    """
    مدیریت گزارشات (فقط سرتیم‌ها) - همه گزارشات
    """
    # ✅ همه گزارشات همه کاربران
    reports = DailyReport.objects.all().select_related(
        'user').order_by('-date', '-created_at')

    # دریافت فیلترها از GET
    selected_user = request.GET.get('user', '')
    selected_status = request.GET.get('status', '')

    # اعمال فیلترها
    if selected_user:
        reports = reports.filter(user_id=selected_user)
    if selected_status:
        reports = reports.filter(status=selected_status)

    # محاسبه آمار
    pending_count = reports.filter(status='pending').count()
    approved_count = reports.filter(status='approved').count()
    rejected_count = reports.filter(status='rejected').count()

    # محاسبه مجموع ساعات کار امروز
    today = timezone.now().date()
    today_reports = reports.filter(date=today)
    total_hours = sum(float(r.duration_hours) for r in today_reports)
    today_approved = today_reports.filter(status='approved').count()

    # لیست همه کاربران برای فیلتر
    from accounts.models import User
    all_users = User.objects.filter(is_active=True).order_by(
        'full_name', 'employee_code')

    # پردازش POST (تایید/رد)
    if request.method == 'POST':
        report_id = request.POST.get('report_id')
        action = request.POST.get('action')

        report = get_object_or_404(DailyReport, id=report_id)

        if action == 'approve':
            report.approve(request.user)
            messages.success(request, f'✅ گزارش "{report.title}" تایید شد.')
        elif action == 'reject':
            report.reject(request.user)
            messages.success(request, f'❌ گزارش "{report.title}" رد شد.')

        return redirect('reports:manage')

    context = {
        'reports': reports,
        'all_users': all_users,  # ← برای فیلتر کردن در قالب
        'pending_count': pending_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
        'total_hours': total_hours,
        'today_approved': today_approved,
        'selected_user': selected_user,
        'selected_status': selected_status,
        'today': today,
    }
    return render(request, 'ManageReports.html', context)


@login_required
@team_leader_required
def manage_attendance(request):
    """
    مانیتورینگ تردد همه کاربران (فقط سرتیم‌ها)
    """
    from accounts.models import User
    from datetime import datetime

    # دریافت همه کاربران فعال
    all_users = User.objects.filter(is_active=True).order_by(
        'full_name', 'employee_code')

    today = timezone.now().date()

    # دریافت فیلترها
    search_query = request.GET.get('search', '').strip()
    status_filter = request.GET.get('status', '')

    # فیلتر بر اساس جستجو
    if search_query:
        all_users = all_users.filter(
            Q(full_name__icontains=search_query) |
            Q(employee_code__icontains=search_query)
        )

    # دریافت تردد امروز همه کاربران
    attendances = Attendance.objects.filter(
        user__in=all_users,
        date=today
    ).select_related('user')

    attendance_dict = {att.user_id: att for att in attendances}

    # ساخت لیست کاربران با اطلاعات تردد
    team_members_data = []
    present_count = 0
    late_count = 0
    leave_count = 0
    absent_count = 0

    for user in all_users:
        attendance = attendance_dict.get(user.id)

        if attendance:
            check_in = attendance.check_in.strftime(
                '%H:%M') if attendance.check_in else None
            check_out = attendance.check_out.strftime(
                '%H:%M') if attendance.check_out else None

            # محاسبه مدت زمان کار
            total_hours = None
            if attendance.check_in and attendance.check_out:
                duration = attendance.check_out - attendance.check_in
                hours = duration.seconds // 3600
                minutes = (duration.seconds % 3600) // 60
                total_hours = f"{hours:02d}:{minutes:02d}"

            # تعیین وضعیت
            if attendance.check_in:
                # ساعت ۹:۰۰ به عنوان زمان شروع کار
                check_in_time = attendance.check_in.time()
                if check_in_time <= datetime.strptime('09:00', '%H:%M').time():
                    today_status = 'present'
                    present_count += 1
                else:
                    today_status = 'late'
                    late_count += 1
            else:
                today_status = 'absent'
                absent_count += 1
        else:
            check_in = None
            check_out = None
            total_hours = None
            today_status = 'absent'
            absent_count += 1

        # اعمال فیلتر وضعیت
        if status_filter and today_status != status_filter:
            continue

        team_members_data.append({
            'id': user.id,
            'full_name': user.full_name or user.employee_code,
            'employee_code': user.employee_code,
            'role': user.get_role_display() if hasattr(user, 'get_role_display') else 'کارمند',
            'team_name': user.team.name if user.team else '-',
            'check_in': check_in,
            'check_out': check_out,
            'total_hours': total_hours,
            'today_status': today_status,
        })

    team_stats = {
        'present': present_count,
        'late': late_count,
        'leave': leave_count,
        'absent': absent_count,
        'total': len(all_users),
    }

    context = {
        'team_members': team_members_data,
        'team_stats': team_stats,
        'today': today,
        'search_query': search_query,
        'status_filter': status_filter,
    }
    return render(request, 'ManageAttendance.html', context)


@login_required
def attendance_check_in(request):
    """
    ثبت زمان ورود
    """
    if request.method == 'POST':
        # بررسی اینکه امروز قبلاً ورود ثبت نشده باشد
        today = timezone.now().date()
        existing = Attendance.objects.filter(
            user=request.user, date=today).first()

        if existing:
            messages.warning(
                request, 'شما امروز قبلاً ورود خود را ثبت کرده‌اید.')
        else:
            attendance = Attendance.objects.create(
                user=request.user,
                date=today,
                check_in=timezone.now()
            )
            messages.success(
                request, f'ورود شما در ساعت {attendance.check_in.strftime("%H:%M")} ثبت شد.')

        return redirect('reports:dashboard')

    return redirect('reports:dashboard')


@login_required
def attendance_check_out(request):
    """
    ثبت زمان خروج
    """
    if request.method == 'POST':
        today = timezone.now().date()
        attendance = Attendance.objects.filter(
            user=request.user, date=today).first()

        if not attendance:
            messages.warning(request, 'شما امروز ورود ثبت نکرده‌اید.')
        elif attendance.check_out:
            messages.warning(
                request, 'شما امروز قبلاً خروج خود را ثبت کرده‌اید.')
        else:
            attendance.check_out = timezone.now()
            attendance.save()
            messages.success(
                request, f'خروج شما در ساعت {attendance.check_out.strftime("%H:%M")} ثبت شد.')

        return redirect('reports:dashboard')

    return redirect('reports:dashboard')


@login_required
def index(request):
    # ===== فقط گزارشات و دانشجویان کاربر جاری =====
    sessions = SessionReport.objects.filter(user=request.user)
    students = Student.objects.filter(user=request.user)

    # آمار جلسات
    total_sessions = sessions.count()
    avg_present = sessions.aggregate(Avg('present_count'))[
        'present_count__avg'] or 0

    # آمار دانشجویان
    total_students = students.count()
    avg_grade = students.aggregate(Avg('grade'))['grade__avg'] or 0
    pass_count = students.filter(status='قبول').count()
    pass_rate = round((pass_count / total_students) *
                      100) if total_students > 0 else 0

    # ===== تبدیل داده‌ها به JSON =====
    sessions_data = []
    for s in sessions:
        sessions_data.append({
            'id': s.id,
            'teacher': s.teacher,
            'course': s.course,
            'sessionNumber': s.session_number,
            'date': s.date,
            'startTime': s.start_time.strftime('%H:%M'),
            'endTime': s.end_time.strftime('%H:%M'),
            'status': s.status,
            'presentCount': s.present_count,
            'absentCount': s.absent_count,
            'taughtTopics': s.taught_topics,
            'nextTopics': s.next_topics,
            'notes': s.notes or '',
        })

    students_data = []
    for st in students:
        students_data.append({
            'id': st.id,
            'firstName': st.first_name,
            'lastName': st.last_name,
            'course': st.course,
            'grade': st.grade,
            'status': st.status,
        })
    import jdatetime

    today = jdatetime.date.today()
    today_str = today.strftime('%Y/%m/%d')

    context = {
        'sessions': sessions,
        'students': students,
        'session_form': SessionReportForm(initial={'date': today_str}),
        'student_form': StudentForm(),
        'total_sessions': total_sessions,
        'total_students': total_students,
        'avg_grade': round(avg_grade, 1),
        'pass_rate': pass_rate,
        'avg_present': round(avg_present, 1),
        'sessions_json': json.dumps(sessions_data, ensure_ascii=False),
        'students_json': json.dumps(students_data, ensure_ascii=False),
    }
    return render(request, 'ostad2.html', context)


@login_required
def session_create(request):
    if request.method == 'POST':
        form = SessionReportForm(request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.user = request.user  # ===== ذخیره کاربر جاری =====
            session.teacher = request.user.full_name or request.user.employee_code
            session.save()
            messages.success(request, '✅ گزارش جلسه با موفقیت ثبت شد')
        else:
            messages.error(request, '❌ خطا در ثبت گزارش')
    return redirect('reports:check')


@login_required
def session_delete(request, pk):
    if request.method == 'POST':
        # ===== فقط گزارشات خود کاربر قابل حذف است =====
        session = get_object_or_404(SessionReport, pk=pk, user=request.user)
        session.delete()
        messages.success(request, '🗑️ گزارش با موفقیت حذف شد')
    return redirect('reports:check')


@login_required
def session_detail(request, pk):
    # ===== فقط گزارشات خود کاربر قابل مشاهده است =====
    session = get_object_or_404(SessionReport, pk=pk, user=request.user)
    return JsonResponse({
        'id': session.id,
        'teacher': session.teacher,
        'course': session.course,
        'session_number': session.session_number,
        'date': session.date,
        'start_time': session.start_time.strftime('%H:%M'),
        'end_time': session.end_time.strftime('%H:%M'),
        'status': session.status,
        'present_count': session.present_count,
        'absent_count': session.absent_count,
        'taught_topics': session.taught_topics,
        'next_topics': session.next_topics,
        'notes': session.notes or '',
    })


@login_required
def session_search(request):
    query = request.GET.get('q', '').strip()
    # ===== فقط در گزارشات خود کاربر جستجو می‌شود =====
    sessions = SessionReport.objects.filter(user=request.user)

    if query:
        sessions = sessions.filter(
            Q(teacher__icontains=query) |
            Q(course__icontains=query) |
            Q(date__icontains=query) |
            Q(taught_topics__icontains=query) |
            Q(next_topics__icontains=query)
        )

    data = []
    for idx, s in enumerate(sessions, 1):
        data.append({
            'id': s.id,
            'index': idx,
            'teacher': s.teacher,
            'course': s.course,
            'session_number': s.session_number,
            'date': s.date,
            'start_time': s.start_time.strftime('%H:%M'),
            'end_time': s.end_time.strftime('%H:%M'),
            'status': s.status,
            'present_count': s.present_count,
            'absent_count': s.absent_count,
            'taught_topics_preview': s.taught_topics[:40] + ('...' if len(s.taught_topics) > 40 else ''),
            'next_topics_preview': s.next_topics[:40] + ('...' if len(s.next_topics) > 40 else ''),
            'status_class': 'success' if s.status == 'برگزار شد' else 'danger' if s.status == 'کنسل شد' else 'info' if s.status == 'آنلاین' else 'warning'
        })
    return JsonResponse(data, safe=False)


@login_required
def student_create(request):
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            student = form.save(commit=False)
            student.user = request.user  # ===== ذخیره کاربر جاری =====
            student.save()
            messages.success(
                request, f'✅ دانشجو {student.first_name} {student.last_name} با موفقیت اضافه شد')
        else:
            messages.error(request, '❌ خطا در ثبت دانشجو')
    return redirect('reports:check')


@login_required
def student_delete(request, pk):
    if request.method == 'POST':
        # ===== فقط دانشجویان خود کاربر قابل حذف است =====
        student = get_object_or_404(Student, pk=pk, user=request.user)
        student.delete()
        messages.success(request, '🗑️ دانشجو با موفقیت حذف شد')
    return redirect('reports:check')


@login_required
def student_update(request, pk):
    if request.method == 'POST':
        # ===== فقط دانشجویان خود کاربر قابل ویرایش است =====
        student = get_object_or_404(Student, pk=pk, user=request.user)
        try:
            data = json.loads(request.body)
            new_grade = float(data.get('grade', 0))
            if 0 <= new_grade <= 100:
                student.grade = new_grade
                student.save()
                return JsonResponse({
                    'success': True,
                    'message': '✅ نمره بروزرسانی شد',
                    'grade': student.grade,
                    'status': student.status
                })
            else:
                return JsonResponse({'success': False, 'message': 'نمره باید بین ۰ تا ۲۰ باشد'}, status=400)
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=400)
    return JsonResponse({'success': False, 'message': 'متد نامعتبر'}, status=405)


@login_required
def student_search(request):
    query = request.GET.get('q', '').strip()
    # ===== فقط در دانشجویان خود کاربر جستجو می‌شود =====
    students = Student.objects.filter(user=request.user)

    if query:
        students = students.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(course__icontains=query)
        )

    data = []
    for idx, s in enumerate(students, 1):
        data.append({
            'id': s.id,
            'index': idx,
            'first_name': s.first_name,
            'last_name': s.last_name,
            'course': s.course,
            'grade': s.grade,
            'status': s.status,
            'status_class': 'pass' if s.status == 'قبول' else 'fail'
        })
    return JsonResponse(data, safe=False)


@login_required
def export_all(request):
    # ===== فقط داده‌های کاربر جاری =====
    data = {
        'sessions': list(SessionReport.objects.filter(user=request.user).values()),
        'students': list(Student.objects.filter(user=request.user).values()),
        'user': request.user.employee_code,
        'exported_at': datetime.now().isoformat(),
    }
    response = JsonResponse(data, json_dumps_params={
                            'ensure_ascii': False, 'indent': 2})
    response['Content-Disposition'] = f'attachment; filename="backup_{request.user.employee_code}.json"'
    return response
