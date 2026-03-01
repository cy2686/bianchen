from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import models
from django.db.models import Count, Avg, Q
from accounts.models import ClassEnrollment, User, Class
from .models import Assignment, AssignmentSubmission, TeachingResource
from .forms import ClassForm
from learning.models import LearningProgress, ProgrammingLanguage

@login_required
def teacher_dashboard(request):
    """教师管理首页"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    # 获取教师创建的所有班级
    teacher_classes = Class.objects.filter(teacher=request.user)
    
    # 基本统计数据
    classes_count = teacher_classes.count()
    assignments_count = Assignment.objects.filter(teacher=request.user).count()
    
    # 学生总数（去重）
    total_students = ClassEnrollment.objects.filter(
        class_obj__in=teacher_classes
    ).values('user').distinct().count()
    
    # 作业提交总数
    submission_count = AssignmentSubmission.objects.filter(
        assignment__teacher=request.user
    ).count()
    
    # 待批改作业
    pending_submissions = AssignmentSubmission.objects.filter(
        assignment__teacher=request.user,
        score=0
    ).select_related('student', 'assignment').order_by('submission_time')[:5]
    
    # 最近班级（按创建时间排序）
    recent_classes = teacher_classes.order_by('-created_at')[:3]
    
    # 最近作业（按发布时间排序）
    recent_assignments = Assignment.objects.filter(
        teacher=request.user
    ).order_by('-created_at')[:3]
    
    # 计算整体学习进度（基于学生完成知识点的情况）
    all_students = User.objects.filter(
        role=User.STUDENT,
        classenrollment__class_obj__in=teacher_classes
    ).distinct()
    
    if all_students.exists():
        total_learning_progress = LearningProgress.objects.filter(
            student__in=all_students
        ).aggregate(
            avg_mastery=Avg('mastery_level'),
            completed_count=Count('id', filter=Q(completed=True))
        )
        
        total_points_count = 0
        completed_points_count = 0
        
        for student in all_students:
            student_progress = LearningProgress.objects.filter(student=student)
            total_points_count += student_progress.count()
            completed_points_count += student_progress.filter(completed=True).count()
        
        overall_progress = int(completed_points_count / total_points_count * 100) if total_points_count > 0 else 0
        avg_mastery = int(total_learning_progress['avg_mastery'] or 0)
    else:
        overall_progress = 0
        avg_mastery = 0
    
    # 作业完成率
    all_submissions = AssignmentSubmission.objects.filter(
        assignment__teacher=request.user
    )
    if all_submissions.exists():
        assignment_completion_rate = int(
            all_submissions.filter(completed=True).count() / all_submissions.count() * 100
        )
    else:
        assignment_completion_rate = 0
    
    # 平均得分
    graded_submissions = all_submissions.filter(score__gt=0)
    if graded_submissions.exists():
        average_score = graded_submissions.aggregate(avg_score=Avg('score'))['avg_score'] or 0
    else:
        average_score = 0
    
    # 学习活跃度（基于最近7天的提交记录）
    from datetime import timedelta
    recent_date = timezone.now() - timedelta(days=7)
    recent_activity_count = all_submissions.filter(
        submission_time__gte=recent_date
    ).count()
    
    if recent_activity_count >= 20:
        activity_level = 'high'
        activity_level_display = '非常活跃'
    elif recent_activity_count >= 10:
        activity_level = 'medium'
        activity_level_display = '比较活跃'
    elif recent_activity_count > 0:
        activity_level = 'low'
        activity_level_display = '一般'
    else:
        activity_level = 'none'
        activity_level_display = '不活跃'
    
    # 最近活动记录
    recent_activities = []
    
    # 学生加入班级记录
    recent_enrollments = ClassEnrollment.objects.filter(
        class_obj__in=teacher_classes
    ).select_related('user', 'class_obj').order_by('-date_joined')[:5]
    
    for enrollment in recent_enrollments:
        if enrollment.user.role == User.STUDENT:
            recent_activities.append({
                'type': 'student_join',
                'icon': 'user-plus',
                'icon_class': 'user-plus',
                'title': '新学生加入',
                'description': f'学生 <strong>{enrollment.user.username}</strong> 加入了班级 <strong>{enrollment.class_obj.name}</strong>',
                'time': enrollment.date_joined
            })
    
    # 作业提交记录
    recent_submissions = AssignmentSubmission.objects.filter(
        assignment__teacher=request.user
    ).select_related('student', 'assignment').order_by('-submission_time')[:5]
    
    for submission in recent_submissions:
        recent_activities.append({
            'type': 'submission',
            'icon': 'clipboard-check',
            'icon_class': 'submission',
            'title': '作业提交',
            'description': f'学生 <strong>{submission.student.username}</strong> 提交了作业 <strong>{submission.assignment.title}</strong>',
            'time': submission.submission_time
        })
    
    # 作业发布记录
    for assignment in recent_assignments:
        recent_activities.append({
            'type': 'assignment_publish',
            'icon': 'file-alt',
            'icon_class': 'assignment',
            'title': '作业发布',
            'description': f'您发布了新作业 <strong>{assignment.title}</strong>',
            'time': assignment.created_at
        })
    
    # 班级创建记录
    for cls in recent_classes:
        recent_activities.append({
            'type': 'class_create',
            'icon': 'users',
            'icon_class': 'class-create',
            'title': '班级创建',
            'description': f'您创建了新班级 <strong>{cls.name}</strong>',
            'time': cls.created_at
        })
    
    # 按时间排序活动记录
    recent_activities.sort(key=lambda x: x['time'], reverse=True)
    recent_activities = recent_activities[:10]
    
    return render(request, 'teaching/teacher_dashboard.html', {
        'classes': classes_count,
        'assignments': assignments_count,
        'total_students': total_students,
        'submission_count': submission_count,
        'pending_submissions': pending_submissions,
        'recent_classes': recent_classes,
        'recent_assignments': recent_assignments,
        'overall_progress': overall_progress,
        'assignment_completion_rate': assignment_completion_rate,
        'average_score': round(average_score, 1),
        'activity_level': activity_level,
        'activity_level_display': activity_level_display,
        'recent_activities': recent_activities,
        'avg_mastery': avg_mastery,
    })

@login_required
def class_management(request):
    """班级管理页面"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    # 获取教师创建的所有班级
    classes = Class.objects.filter(teacher=request.user)
    return render(request, 'teaching/class_management.html', {
        'classes': classes
    })

@login_required
def create_class(request):
    """创建新班级"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        form = ClassForm(request.POST)
        if form.is_valid():
            new_class = form.save(commit=False)
            new_class.teacher = request.user
            new_class.save()
            messages.success(request, f'班级 "{new_class.name}" 创建成功')
            return redirect('class_management')
    else:
        form = ClassForm()
    
    return render(request, 'teaching/create_class.html', {
        'form': form
    })

@login_required
def edit_class(request, class_id):
    """编辑班级信息"""
    class_obj = get_object_or_404(Class, id=class_id)
    
    # 验证权限
    if request.user.role != User.TEACHER or class_obj.teacher != request.user:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        form = ClassForm(request.POST, instance=class_obj)
        if form.is_valid():
            form.save()
            messages.success(request, f'班级 "{class_obj.name}" 更新成功')
            return redirect('class_management')
    else:
        form = ClassForm(instance=class_obj)
    
    return render(request, 'teaching/edit_class.html', {
        'form': form,
        'class': class_obj
    })

@login_required
def delete_class(request, class_id):
    """删除班级"""
    class_obj = get_object_or_404(Class, id=class_id)
    
    # 验证权限
    if request.user.role != User.TEACHER or class_obj.teacher != request.user:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        class_name = class_obj.name
        class_obj.delete()
        messages.success(request, f'班级 "{class_name}" 已删除')
        return redirect('class_management')
    
    return render(request, 'teaching/delete_class.html', {
        'class': class_obj
    })

@login_required
def class_students(request, class_id):
    """查看班级学生列表"""
    class_obj = get_object_or_404(Class, id=class_id)
    
    # 验证权限
    if request.user.role != User.TEACHER or class_obj.teacher != request.user:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    # 获取学生及他们的加入时间
    students = []
    for student in class_obj.students.all():
        # 获取该学生加入当前班级的记录
        enrollment = ClassEnrollment.objects.get(user=student, class_obj=class_obj)
        students.append({
            'student': student,
            'date_joined': enrollment.date_joined
        })
    
    return render(request, 'teaching/class_students.html', {
        'class_obj': class_obj,
        'students': students  # 现在是包含学生对象和加入时间的字典列表
    })
@login_required
def assignment_management(request):
    """作业管理页面"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    # 获取教师创建的所有作业
    assignments = Assignment.objects.filter(teacher=request.user)
    return render(request, 'teaching/assignment_management.html', {
        'assignments': assignments
    })
@login_required
def add_student_to_class(request, class_id):
    """向班级添加学生"""
    class_obj = get_object_or_404(Class, id=class_id)
    
    # 验证权限（必须是班级的老师）
    if request.user.role != User.TEACHER or class_obj.teacher != request.user:
        messages.error(request, '没有权限执行此操作')
        return redirect('class_management')
    
    if request.method == 'POST':
        student_username = request.POST.get('student_username', '').strip()
        # 查找学生（通过用户名或学号）
        try:
            student = User.objects.get(
                role=User.STUDENT, 
                username=student_username  # 或 student_id=student_username
            )
            # 绑定学生到班级（通过中间表ClassEnrollment）
            ClassEnrollment.objects.create(
                user=student,
                class_obj=class_obj
            )
            messages.success(request, f'已成功添加学生：{student.username}')
        except User.DoesNotExist:
            messages.error(request, f'未找到学生：{student_username}（请确认用户名或学号正确）')
        except Exception as e:
            messages.error(request, f'添加失败：{str(e)}')
    
    return redirect('class_students', class_id=class_id)


@login_required
def create_assignment(request):
    """创建新作业"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        class_ids = request.POST.getlist('classes')
        question_ids = request.POST.getlist('questions')
        assignment_type = request.POST.get('assignment_type', 'question')
        content = request.POST.get('content', '')
        
        assignment = Assignment.objects.create(
            title=title,
            description=description,
            teacher=request.user,
            start_time=start_time,
            end_time=end_time,
            assignment_type=assignment_type,
            content=content
        )
        
        if class_ids:
            assignment.classes.set(class_ids)
        
        if assignment_type == 'question' and question_ids:
            assignment.questions.set(question_ids)
        
        messages.success(request, '作业创建成功')
        return redirect('assignment_management')
    
    classes = Class.objects.filter(teacher=request.user)
    from coding.models import Question
    questions = Question.objects.all()
    
    return render(request, 'teaching/create_assignment.html', {
        'classes': classes,
        'questions': questions
    })


@login_required
def edit_assignment(request, assignment_id):
    """编辑作业"""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    
    if request.user.role != User.TEACHER or assignment.teacher != request.user:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        class_ids = request.POST.getlist('classes')
        question_ids = request.POST.getlist('questions')
        assignment_type = request.POST.get('assignment_type', 'question')
        content = request.POST.get('content', '')
        
        assignment.title = title
        assignment.description = description
        assignment.start_time = start_time
        assignment.end_time = end_time
        assignment.assignment_type = assignment_type
        assignment.content = content
        assignment.save()
        
        if class_ids:
            assignment.classes.set(class_ids)
        else:
            assignment.classes.clear()
        
        if assignment_type == 'question':
            if question_ids:
                assignment.questions.set(question_ids)
            else:
                assignment.questions.clear()
        
        messages.success(request, '作业更新成功')
        return redirect('assignment_management')
    
    classes = Class.objects.filter(teacher=request.user)
    # 获取所有题目（实际应该根据语言或难度筛选）
    from coding.models import Question
    questions = Question.objects.all()
    
    return render(request, 'teaching/edit_assignment.html', {
        'assignment': assignment,
        'classes': classes,
        'questions': questions
    })


@login_required
def delete_assignment(request, assignment_id):
    """删除作业"""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    
    # 验证权限
    if request.user.role != User.TEACHER or assignment.teacher != request.user:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        assignment.delete()
        messages.success(request, '作业删除成功')
        return redirect('assignment_management')
    
    return render(request, 'teaching/delete_assignment.html', {
        'assignment': assignment
    })

@login_required
def assignment_submissions(request, assignment_id):
    """查看作业提交情况"""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    
    if request.user.role != User.TEACHER or assignment.teacher != request.user:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    submissions = AssignmentSubmission.objects.filter(
        assignment=assignment
    ).select_related('student').order_by('submission_time')
    
    return render(request, 'teaching/assignment_submissions.html', {
        'assignment': assignment,
        'submissions': submissions
    })

@login_required
def grade_submission(request, submission_id):
    """批改学生作业"""
    submission = get_object_or_404(AssignmentSubmission, id=submission_id)
    assignment = submission.assignment
    
    if request.user.role != User.TEACHER or assignment.teacher != request.user:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        score = request.POST.get('score', 0)
        teacher_comment = request.POST.get('teacher_comment', '')
        
        try:
            score = int(score)
        except (ValueError, TypeError):
            score = 0
        
        submission.score = score
        submission.teacher_comment = teacher_comment
        submission.graded_at = timezone.now()
        submission.graded_by = request.user
        submission.save()
        
        messages.success(request, f'已批改 {submission.student.username} 的作业，得分：{score}')
        return redirect('assignment_submissions', assignment_id=assignment.id)
    
    return render(request, 'teaching/grade_submission.html', {
        'submission': submission,
        'assignment': assignment
    })

@login_required
def class_statistics(request, class_id):
    """班级统计信息"""
    class_obj = get_object_or_404(Class, id=class_id)
    
    if request.user.role != User.TEACHER or class_obj.teacher != request.user:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    students_count = class_obj.students.count()
    assignments = Assignment.objects.filter(classes=class_obj)
    assignments_count = assignments.count()
    
    total_submissions = 0
    completed_submissions = 0
    total_score = 0
    graded_count = 0
    
    for assignment in assignments:
        submissions = AssignmentSubmission.objects.filter(assignment=assignment)
        total_submissions += submissions.count()
        completed_submissions += submissions.filter(completed=True).count()
        
        for sub in submissions.filter(score__gt=0):
            total_score += sub.score
            graded_count += 1
    
    avg_score = total_score / graded_count if graded_count > 0 else 0
    completion_rate = (completed_submissions / total_submissions * 100) if total_submissions > 0 else 0
    
    student_stats = []
    for student in class_obj.students.all():
        submissions = AssignmentSubmission.objects.filter(
            student=student,
            assignment__in=assignments
        )
        
        submitted_count = submissions.count()
        completed_count = submissions.filter(completed=True).count()
        avg_student_score = submissions.filter(score__gt=0).aggregate(
            avg=models.Avg('score')
        )['avg'] or 0
        
        student_stats.append({
            'student': student,
            'submitted': submitted_count,
            'completed': completed_count,
            'avg_score': round(avg_student_score, 2)
        })
    
    return render(request, 'teaching/class_statistics.html', {
        'class': class_obj,
        'students_count': students_count,
        'assignments_count': assignments_count,
        'total_submissions': total_submissions,
        'completion_rate': round(completion_rate, 2),
        'avg_score': round(avg_score, 2),
        'student_stats': student_stats
    })


@login_required
def resource_management(request):
    """教学资源管理"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    resources = TeachingResource.objects.filter(teacher=request.user).order_by('-created_at')
    
    return render(request, 'teaching/resource_management.html', {
        'resources': resources
    })


@login_required
def upload_resource(request):
    """上传教学资源"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        resource_type = request.POST.get('resource_type')
        external_url = request.POST.get('external_url', '')
        language_id = request.POST.get('language')
        
        language = None
        if language_id:
            language = get_object_or_404(ProgrammingLanguage, id=language_id)
        
        resource = TeachingResource.objects.create(
            title=title,
            description=description,
            resource_type=resource_type,
            external_url=external_url,
            teacher=request.user,
            language=language
        )
        
        if request.FILES.get('file'):
            resource.file = request.FILES.get('file')
            resource.save()
        
        messages.success(request, '资源上传成功')
        return redirect('resource_management')
    
    languages = ProgrammingLanguage.objects.all()
    return render(request, 'teaching/upload_resource.html', {
        'languages': languages
    })


@login_required
def delete_resource(request, resource_id):
    """删除教学资源"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    resource = get_object_or_404(TeachingResource, id=resource_id, teacher=request.user)
    resource.delete()
    messages.success(request, '资源删除成功')
    return redirect('resource_management')


@login_required
def ai_generate_questions(request):
    """AI辅助出题"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    from django.http import JsonResponse
    from api.services import AliyunLLMService
    
    if request.method == 'POST':
        try:
            knowledge_point = request.POST.get('knowledge_point', '').strip()
            difficulty = request.POST.get('difficulty', 'medium')
            question_count = int(request.POST.get('question_count', 3))
            
            if not knowledge_point:
                return JsonResponse({'success': False, 'error': '请输入知识点'})
            
            difficulty_map = {
                'easy': '简单',
                'medium': '中等', 
                'hard': '困难'
            }
            
            prompt = f"""Generate {question_count} {difficulty_map.get(difficulty, 'medium')} difficulty Python programming exercises about "{knowledge_point}".

Format (separate each question with ===):
===
Title: [question description]
Input: [input example]
Output: [output example]
Answer: [Python code]
===

Requirements:
1. Only output questions, no analysis
2. Use Chinese for question content
3. Questions must be solvable
4. Answer must be Python code
"""
            
            response = AliyunLLMService.generate_code_feedback(
                code=prompt,
                language='出题',
                timeout_seconds=60.0
            )
            
            if response:
                return JsonResponse({'success': True, 'questions': response})
            else:
                return JsonResponse({'success': False, 'error': 'AI服务暂时不可用'})
                
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return render(request, 'teaching/ai_generate_questions.html')


@login_required
def ai_generate_lesson_plan(request):
    """AI教案生成"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    from django.http import JsonResponse
    from api.services import AliyunLLMService
    
    if request.method == 'POST':
        try:
            course_name = request.POST.get('course_name', '').strip()
            topic = request.POST.get('topic', '').strip()
            duration = request.POST.get('duration', '2小时')
            student_level = request.POST.get('student_level', 'beginner')
            
            if not course_name or not topic:
                return JsonResponse({'success': False, 'error': '请填写课程信息和主题'})
            
            level_map = {
                'beginner': '初学者',
                'intermediate': '有一定基础',
                'advanced': '高级'
            }
            
            prompt = f"""Generate lesson plan, no analysis.

Course: {course_name}
Topic: {topic}
Duration: {duration}
Student Level: {level_map.get(student_level, 'beginner')}

Format:
## Teaching Objectives
- obj1
- obj2

## Content
- point1
- point2

## Steps
1. Intro
2. Teach
3. Practice
4. Summary

## Exercises
questions and answers

Only output lesson plan."""
            
            response = AliyunLLMService.generate_code_feedback(
                code=prompt,
                language='教案',
                timeout_seconds=60.0
            )
            
            if response:
                return JsonResponse({'success': True, 'lesson_plan': response})
            else:
                return JsonResponse({'success': False, 'error': 'AI服务暂时不可用'})
                
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return render(request, 'teaching/ai_generate_lesson_plan.html')


@login_required
def quick_generate_questions(request):
    """快速生成课堂练习"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    from django.http import JsonResponse
    from api.services import AliyunLLMService
    from learning.models import KnowledgePoint
    
    if request.method == 'POST':
        try:
            language_id = request.POST.get('language_id')
            count = int(request.POST.get('count', 5))
            
            language = get_object_or_404(ProgrammingLanguage, id=language_id)
            points = KnowledgePoint.objects.filter(language=language)[:10]
            
            if not points:
                return JsonResponse({'success': False, 'error': '该语言暂无知识点'})
            
            points_list = ', '.join([p.title for p in points])
            
            prompt = f"""Generate {count} {language.name} practice questions, one per line, no explanation.

Topics: {points_list}

Output:
1. question
2. question
3. question

Only output questions, one per line."""
            
            response = AliyunLLMService.generate_code_feedback(
                code=prompt,
                language='快速出题',
                timeout_seconds=30.0
            )
            
            if response:
                return JsonResponse({'success': True, 'questions': response})
            else:
                return JsonResponse({'success': False, 'error': 'AI服务暂时不可用'})
                
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    languages = ProgrammingLanguage.objects.all()
    return render(request, 'teaching/quick_generate_questions.html', {
        'languages': languages
    })


@login_required
def export_questions(request):
    """导出题目"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    from django.http import HttpResponse
    from coding.models import Question
    
    if request.method == 'POST':
        question_ids = request.POST.getlist('question_ids')
        export_format = request.POST.get('format', 'txt')
        
        questions = Question.objects.filter(id__in=question_ids)
        
        if export_format == 'txt':
            content = ''
            for q in questions:
                content += f"【{q.title}】\n"
                content += f"题目描述：{q.description}\n"
                content += f"难度：{q.get_difficulty_display()}\n"
                content += f"输入示例：{q.example_input}\n"
                content += f"输出示例：{q.example_output}\n"
                content += '-' * 50 + '\n\n'
            
            response = HttpResponse(content, content_type='text/plain; charset=utf-8')
            response['Content-Disposition'] = 'attachment; filename="questions.txt"'
            return response
        
        elif export_format == 'html':
            content = '<html><head><meta charset="utf-8"><title>题目导出</title></head><body>'
            for q in questions:
                content += f"<h3>{q.title}</h3>"
                content += f"<p><strong>题目描述：</strong>{q.description}</p>"
                content += f"<p><strong>难度：</strong>{q.get_difficulty_display()}</p>"
                content += f"<p><strong>输入示例：</strong>{q.example_input}</p>"
                content += f"<p><strong>输出示例：</strong>{q.example_output}</p><hr>"
            content += '</body></html>'
            
            response = HttpResponse(content, content_type='text/html; charset=utf-8')
            response['Content-Disposition'] = 'attachment; filename="questions.html"'
            return response
    
    questions = Question.objects.all()[:50]
    return render(request, 'teaching/export_questions.html', {
        'questions': questions
    })