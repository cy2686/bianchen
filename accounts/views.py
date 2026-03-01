from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout, update_session_auth_hash
from django.contrib import messages
from django.http import HttpResponse
from .models import User
from learning.models import KnowledgePoint, ProgrammingLanguage
from coding.models import Question as CodingQuestion
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.files.storage import FileSystemStorage
from django.http import JsonResponse
import os




def register(request):
    if request.method == 'POST':
        # 验证请求方法和CSRF
        if not request.POST.get('csrfmiddlewaretoken'):
            messages.error(request, '表单验证失败，请刷新页面重试')
            return redirect('register')

        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role', 'student')

        # 强制限制角色（禁止注册管理员）
        if role not in ['student', 'teacher']:
            role = 'student'

        # 基础验证
        if User.objects.filter(username=username).exists():
            messages.error(request, '用户名已存在')
            return redirect('register')
        
        if not password or len(password) < 6:
            messages.error(request, '密码不能为空且长度不能少于6位')
            return redirect('register')

        # 角色特定字段验证
        role_data = {}
        if role == 'student':
            student_id = request.POST.get('student_id', '').strip()
            major = request.POST.get('major', '').strip()
            if not student_id:
                messages.error(request, '学号不能为空')
                return redirect('register')
            role_data = {'student_id': student_id, 'major': major}
        elif role == 'teacher':
            teacher_id = request.POST.get('teacher_id', '').strip()
            department = request.POST.get('department', '').strip()
            if not teacher_id:
                messages.error(request, '工号不能为空')
                return redirect('register')
            role_data = {'teacher_id': teacher_id, 'department': department}
        
        # 创建用户
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                role=role,
                **role_data
            )
            messages.success(request, '注册成功，请登录')
            return redirect('login')
        except Exception as e:
            messages.error(request, f'注册失败：{str(e)}')
            return redirect('register')
    
    return render(request, 'accounts/register.html')

# 其他视图保持不变...

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            # 根据角色跳转对应仪表盘（关键修改）
            if user.role == User.STUDENT:
                return redirect('student_dashboard')  # 学生仪表盘
            elif user.role == User.TEACHER:
                return redirect('teacher_dashboard')  # 教师仪表盘
            elif user.role == User.ADMIN:
                return redirect('admin_dashboard')    # 管理员仪表盘（后续需实现）
        else:
            messages.error(request, '用户名或密码错误')
    
    return render(request, 'accounts/login.html')

@login_required
def logout_view(request):
    logout(request)
    messages.success(request, '已成功退出登录')
    return redirect('login')

def password_reset_request(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        try:
            user = User.objects.get(username=username)
            messages.success(request, '密码重置链接已发送（模拟）')
            return redirect('login')
        except User.DoesNotExist:
            messages.error(request, '用户名不存在')
    
    return render(request, 'accounts/password_reset.html')


@login_required
def profile_view(request):
    """显示个人资料页面"""
    return render(request, 'accounts/profile.html', {'user': request.user})


@login_required
def edit_profile(request):
    """编辑个人资料"""
    if request.method == 'POST':
        # 获取表单数据
        full_name = request.POST.get('full_name', '')
        email = request.POST.get('email', '')
        phone = request.POST.get('phone', '')
        programming_level = request.POST.get('programming_level', '')
        
        # 更新用户信息
        user = request.user
        if full_name:
            user.first_name = full_name.split(' ')[0] if ' ' in full_name else full_name
            user.last_name = ' '.join(full_name.split(' ')[1:]) if ' ' in full_name else ''
        if email:
            user.email = email
        if phone:
            user.phone = phone
        if programming_level:
            user.programming_level = programming_level
        
        # 保存更新
        user.save()
        messages.success(request, '个人资料更新成功')
        return redirect('profile')
    
    return render(request, 'accounts/edit_profile.html', {'user': request.user})


@login_required
def change_password(request):
    """修改密码"""
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # 更新会话，避免用户被登出
            messages.success(request, '密码修改成功')
            return redirect('profile')
        else:
            messages.error(request, '密码修改失败，请检查输入')
    else:
        form = PasswordChangeForm(request.user)
    
    return render(request, 'accounts/change_password.html', {'form': form})


@login_required
def upload_avatar(request):
    """上传头像"""
    if request.method == 'POST' and request.FILES.get('avatar'):
        avatar = request.FILES['avatar']
        
        # 验证文件类型
        if not avatar.name.endswith(('.jpg', '.jpeg', '.png', '.gif')):
            messages.error(request, '只支持JPG、JPEG、PNG和GIF格式的图片')
            return redirect('profile')
        
        # 验证文件大小
        if avatar.size > 2 * 1024 * 1024:  # 2MB
            messages.error(request, '头像文件大小不能超过2MB')
            return redirect('profile')
        
        # 保存头像
        fs = FileSystemStorage(location=os.path.join('media', 'avatars'))
        filename = f"{request.user.id}_{avatar.name}"
        filepath = fs.save(filename, avatar)
        
        # 更新用户头像URL
        user = request.user
        user.avatar = os.path.join('avatars', filename)
        user.save()
        
        messages.success(request, '头像上传成功')
        return redirect('profile')
    
    return redirect('profile')


@login_required
def admin_dashboard(request):
    """管理员仪表盘"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    teachers = User.objects.filter(role=User.TEACHER).count()
    students = User.objects.filter(role=User.STUDENT).count()
    total_users = User.objects.exclude(role=User.ADMIN).count()
    
    return render(request, 'accounts/admin_dashboard.html', {
        'teachers': teachers,
        'students': students,
        'total_users': total_users
    })


@login_required
def manage_teachers(request):
    """管理教师用户"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    teachers = User.objects.filter(role=User.TEACHER).order_by('-date_joined')
    
    return render(request, 'accounts/manage_teachers.html', {
        'teachers': teachers
    })


@login_required
def manage_students(request):
    """管理学生用户"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    students = User.objects.filter(role=User.STUDENT).order_by('-date_joined')
    
    return render(request, 'accounts/manage_students.html', {
        'students': students
    })


@login_required
def create_user(request):
    """创建用户"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role')
        student_id = request.POST.get('student_id', '')
        teacher_id = request.POST.get('teacher_id', '')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, '用户名已存在')
            return redirect('create_user')
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            student_id=student_id if role == User.STUDENT else None,
            teacher_id=teacher_id if role == User.TEACHER else None
        )
        
        messages.success(request, f'用户 {username} 创建成功')
        
        if role == User.TEACHER:
            return redirect('manage_teachers')
        else:
            return redirect('manage_students')
    
    return render(request, 'accounts/create_user.html')

def manage_knowledge_points(request):
    """管理知识点"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    language_id = request.GET.get('language')
    
    languages = ProgrammingLanguage.objects.all()
    
    if language_id:
        knowledge_points = KnowledgePoint.objects.filter(language_id=language_id).order_by('-created_at')
    else:
        knowledge_points = KnowledgePoint.objects.all().order_by('-created_at')
    
    return render(request, 'accounts/manage_knowledge_points.html', {
        'knowledge_points': knowledge_points,
        'languages': languages,
        'selected_language': int(language_id) if language_id else None
    })


@login_required
def create_knowledge_point(request):
    """创建知识点"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        language_id = request.POST.get('language')
        content = request.POST.get('content')
        video_url = request.POST.get('video_url')
        difficulty = request.POST.get('difficulty', 1)
        
        KnowledgePoint.objects.create(
            title=title,
            language_id=language_id,
            content=content,
            video_url=video_url,
            difficulty=difficulty
        )
        
        messages.success(request, '知识点创建成功')
        return redirect('manage_knowledge_points')
    
    languages = ProgrammingLanguage.objects.all()
    return render(request, 'accounts/create_knowledge_point.html', {
        'languages': languages
    })


@login_required
def edit_knowledge_point(request, point_id):
    """编辑知识点"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    knowledge_point = get_object_or_404(KnowledgePoint, id=point_id)
    
    if request.method == 'POST':
        knowledge_point.title = request.POST.get('title')
        knowledge_point.language_id = request.POST.get('language')
        knowledge_point.content = request.POST.get('content')
        knowledge_point.video_url = request.POST.get('video_url')
        knowledge_point.difficulty = request.POST.get('difficulty', 1)
        knowledge_point.save()
        
        messages.success(request, '知识点更新成功')
        return redirect('manage_knowledge_points')
    
    languages = ProgrammingLanguage.objects.all()
    return render(request, 'accounts/edit_knowledge_point.html', {
        'knowledge_point': knowledge_point,
        'languages': languages
    })


@login_required
def delete_knowledge_point(request, point_id):
    """删除知识点"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    knowledge_point = get_object_or_404(KnowledgePoint, id=point_id)
    knowledge_point.delete()
    
    messages.success(request, '知识点已删除')
    return redirect('manage_knowledge_points')


@login_required
def manage_questions(request):
    """管理题库"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    language_id = request.GET.get('language')
    difficulty = request.GET.get('difficulty')
    
    questions = CodingQuestion.objects.all()
    
    if language_id:
        questions = questions.filter(language_id=language_id)
    if difficulty:
        questions = questions.filter(difficulty=difficulty)
    
    questions = list(questions.order_by('-created_at'))
    
    languages = ProgrammingLanguage.objects.all()
    
    return render(request, 'accounts/manage_questions.html', {
        'questions': questions,
        'languages': languages,
        'selected_language': int(language_id) if language_id else None,
        'selected_difficulty': difficulty
    })


@login_required
def create_question(request):
    """创建题目"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        language_id = request.POST.get('language')
        difficulty = request.POST.get('difficulty')
        example_input = request.POST.get('example_input')
        example_output = request.POST.get('example_output')
        solution = request.POST.get('solution')
        hint = request.POST.get('hint')
        
        CodingQuestion.objects.create(
            title=title,
            description=description,
            language_id=language_id,
            difficulty=difficulty,
            example_input=example_input,
            example_output=example_output,
            solution=solution,
            hint=hint
        )
        
        messages.success(request, '题目创建成功')
        return redirect('manage_questions')
    
    languages = ProgrammingLanguage.objects.all()
    return render(request, 'accounts/create_question.html', {
        'languages': languages
    })


@login_required
def edit_question(request, question_id):
    """编辑题目"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    question = get_object_or_404(CodingQuestion, id=question_id)
    
    if request.method == 'POST':
        question.title = request.POST.get('title')
        question.description = request.POST.get('description')
        question.language_id = request.POST.get('language')
        question.difficulty = request.POST.get('difficulty')
        question.example_input = request.POST.get('example_input')
        question.example_output = request.POST.get('example_output')
        question.solution = request.POST.get('solution')
        question.hint = request.POST.get('hint')
        question.save()
        
        messages.success(request, '题目更新成功')
        return redirect('manage_questions')
    
    languages = ProgrammingLanguage.objects.all()
    return render(request, 'accounts/edit_question.html', {
        'question': question,
        'languages': languages
    })


@login_required
def delete_question(request, question_id):
    """删除题目"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    question = get_object_or_404(CodingQuestion, id=question_id)
    question.delete()
    
    messages.success(request, '题目已删除')
    return redirect('manage_questions')


@login_required
def edit_user(request, user_id):
    """编辑用户"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    target_user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        target_user.email = request.POST.get('email')
        target_user.first_name = request.POST.get('first_name', '')
        target_user.last_name = request.POST.get('last_name', '')
        
        if request.POST.get('password'):
            target_user.set_password(request.POST.get('password'))
        
        if target_user.role == User.STUDENT:
            target_user.student_id = request.POST.get('student_id', '')
            target_user.major = request.POST.get('major', '')
        elif target_user.role == User.TEACHER:
            target_user.teacher_id = request.POST.get('teacher_id', '')
            target_user.department = request.POST.get('department', '')
        
        target_user.save()
        messages.success(request, f'用户 {target_user.username} 更新成功')
        
        if target_user.role == User.TEACHER:
            return redirect('manage_teachers')
        else:
            return redirect('manage_students')
    
    return render(request, 'accounts/edit_user.html', {
        'edit_user': target_user
    })


@login_required
def delete_user(request, user_id):
    """删除用户"""
    if request.user.role != User.ADMIN:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    target_user = get_object_or_404(User, id=user_id)
    
    if target_user.role == User.ADMIN:
        messages.error(request, '不能删除管理员')
        return redirect('admin_dashboard')
    
    username = target_user.username
    role = target_user.role
    target_user.delete()
    
    messages.success(request, f'用户 {username} 已删除')
    
    if role == User.TEACHER:
        return redirect('manage_teachers')
    else:
        return redirect('manage_students')