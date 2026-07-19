from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from .models import Task, TaskComment
from .forms import TaskForm, TaskCommentForm
from accounts.decorators import team_leader_required


@login_required
def task_list(request):
    user = request.user

    tasks = Task.objects.filter(
        Q(created_by=user) | Q(assigned_to=user)
    ).distinct()

    # فیلتر وضعیت
    status_filter = request.GET.get('status', '')
    if status_filter:
        tasks = tasks.filter(status=status_filter)

    # ✅ اضافه شد: فیلتر اولویت
    priority_filter = request.GET.get('priority', '')
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)

    # ✅ ترتیب درست با CASE WHEN
    from django.db.models import Case, When, IntegerField
    tasks = tasks.annotate(
        priority_order=Case(
            When(priority='urgent', then=4),
            When(priority='high', then=3),
            When(priority='medium', then=2),
            When(priority='low', then=1),
            default=0,
            output_field=IntegerField(),
        )
    ).order_by('-priority_order', 'due_date')

    from accounts.models import User
    users = User.objects.filter(is_active=True)

    context = {
        'tasks': tasks,
        'status_filter': status_filter,
        'priority_filter': priority_filter,  # ✅ اضافه شد
        'users': users,
    }
    return render(request, 'Tasks.html', context)


@login_required
def task_create(request):
    if request.method == 'POST':
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.status = Task.Status.PENDING
            task.save()
            messages.success(request, 'تسک با موفقیت ایجاد شد.')
            return redirect('tasks:list')
        else:

            # ✅ نمایش دقیق خطاها
            error_messages = []
            print(error_messages)
            for field, errors in form.errors.items():
                for error in errors:
                    error_messages.append(f'{field}: {error}')
            messages.error(
                request, f'خطا در ایجاد تسک: {" | ".join(error_messages)}')
            return redirect('tasks:list')

    return redirect('tasks:list')


@login_required
def task_detail(request, task_id):
    """
    نمایش جزئیات تسک
    """
    task = get_object_or_404(Task, id=task_id)

    # فقط کاربرانی که تسک رو ایجاد کردن یا بهشون اختصاص داده شده می‌تونن ببینن
    if request.user != task.created_by and request.user != task.assigned_to:
        messages.error(request, 'شما دسترسی به این تسک ندارید.')
        return redirect('tasks:list')

    comments = task.comments.all().order_by('-created_at')

    if request.method == 'POST':
        comment_form = TaskCommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.task = task
            comment.user = request.user
            comment.save()
            messages.success(request, 'نظر شما با موفقیت ثبت شد.')
            return redirect('tasks:detail', task_id=task.id)
    else:
        comment_form = TaskCommentForm()

    # دریافت لیست کاربران برای مودال
    from accounts.models import User
    users = User.objects.filter(is_active=True)

    context = {
        'task': task,
        'comments': comments,
        'comment_form': comment_form,
        'users': users,
    }
    return render(request, 'task_detail.html', context)  # ← تغییر به قالب جدید


@login_required
def task_edit(request, task_id):
    """
    ویرایش تسک (فقط توسط ایجادکننده)
    """
    task = get_object_or_404(Task, id=task_id, created_by=request.user)

    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'تسک با موفقیت ویرایش شد.')
            return redirect('tasks:list')
        else:
            # نمایش خطاهای فرم
            error_messages = []
            for field, errors in form.errors.items():
                for error in errors:
                    error_messages.append(f'{field}: {error}')
            messages.error(
                request, f'خطا در ویرایش تسک: {" | ".join(error_messages)}')
            return redirect('tasks:detail', task_id=task.id)

    # اگر درخواست GET بود، به صفحه جزئیات هدایت کن
    return redirect('tasks:detail', task_id=task.id)


@login_required
def task_delete(request, task_id):
    """
    حذف تسک (فقط توسط ایجادکننده)
    """
    task = get_object_or_404(Task, id=task_id, created_by=request.user)

    if request.method in ['GET', 'POST']:
        task.delete()
        messages.success(request, 'تسک با موفقیت حذف شد.')
        return redirect('tasks:list')

    return redirect('tasks:list')


@login_required
def task_change_status(request, task_id):
    """
    تغییر وضعیت تسک (فقط توسط شخصی که تسک بهش اختصاص داده شده)
    """
    task = get_object_or_404(Task, id=task_id, assigned_to=request.user)

    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Task.Status.choices):
            task.status = new_status
            if new_status == Task.Status.DONE:
                task.completed_at = timezone.now()
            task.save()
            messages.success(
                request, f'وضعیت تسک به "{task.get_status_display()}" تغییر یافت.')
        else:
            messages.error(request, 'وضعیت نامعتبر است.')

    return redirect('tasks:list')


@login_required
@team_leader_required
def team_tasks(request):
    if not request.user.team:
        messages.warning(request, 'شما به هیچ تیمی اختصاص داده نشده‌اید.')
        return redirect('tasks:list')

    team_members = request.user.team.members.all()

    # ✅ تسک‌هایی که سرتیم ایجاد کرده یا به تیم assign شده
    tasks = Task.objects.filter(
        Q(created_by=request.user) | Q(assigned_to__in=team_members)
    ).distinct()

    from django.db.models import Case, When, IntegerField
    tasks = tasks.annotate(
        priority_order=Case(
            When(priority='urgent', then=4),
            When(priority='high', then=3),
            When(priority='medium', then=2),
            When(priority='low', then=1),
            default=0,
            output_field=IntegerField(),
        )
    ).order_by('-priority_order', 'due_date')

    from accounts.models import User
    users = User.objects.filter(is_active=True)

    context = {
        'tasks': tasks,
        'team_members': team_members,
        'users': users,
    }
    return render(request, 'Tasks.html', context)
