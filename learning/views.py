from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models import Avg
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from .models import LearningProgress, KnowledgePoint, ProgrammingLanguage, KnowledgeGraph, PracticeDuration, LearningPlan
from .recommender import Recommender, calculate_learning_score, get_skill_gap_analysis, check_and_award_achievements, get_user_achievements, get_achievement_progress, get_practice_statistics, get_language_statistics
from accounts.models import User, Class, ClassEnrollment
from teaching.models import Assignment, AssignmentSubmission
from coding.models import Question, Submission
from api.services import AliyunLLMService


@login_required
def home(request):
    """根据用户角色重定向到对应仪表盘"""
    if request.user.role == User.STUDENT:
        return redirect('student_dashboard')
    elif request.user.role == User.TEACHER:
        return redirect('teacher_dashboard')
    elif request.user.role == User.ADMIN:
        return redirect('admin_dashboard')
    return render(request, 'learning/home.html', {'user': request.user})


@login_required
def main_languages(request):
    """展示所有编程语言"""
    languages = ProgrammingLanguage.objects.all()
    return render(request, 'learning/main_languages.html', {
        'languages': languages
    })


@login_required
def knowledge_points(request, language_id):
    """展示特定语言的知识点"""
    language = get_object_or_404(ProgrammingLanguage, id=language_id)
    points = KnowledgePoint.objects.filter(language=language)
    
    # 获取用户学习进度
    progress = {
        lp.knowledge_point.id: lp.completed 
        for lp in LearningProgress.objects.filter(
            student=request.user, 
            knowledge_point__in=points
        )
    }
    
    return render(request, 'learning/knowledge_points.html', {
        'language': language,
        'points': points,
        'progress': progress
    })


@login_required
def knowledge_detail(request, point_id):
    """知识点详情页，添加前后知识点导航功能"""
    import re
    point = get_object_or_404(KnowledgePoint, id=point_id)
    
    # 更新学习进度
    progress, created = LearningProgress.objects.get_or_create(
        student=request.user,
        knowledge_point=point,
        defaults={'completed': False, 'last_accessed': timezone.now(), 'mastery_level': 10}
    )
    # 更新最后访问时间和掌握度
    if not created:
        progress.last_accessed = timezone.now()
        # 增加掌握度（每次访问增加5%，最高不超过80%）
        if progress.mastery_level < 80:
            progress.mastery_level = min(progress.mastery_level + 5, 80)
        progress.save()
    
    # 处理B站视频URL，转换为嵌入播放器URL
    video_embed_url = None
    if point.video_url and 'bilibili.com' in point.video_url:
        match = re.search(r'BV([a-zA-Z0-9]{10})', point.video_url)
        if match:
            bvid = 'BV' + match.group(1)
            video_embed_url = f'https://player.bilibili.com/player.html?bvid={bvid}&page=1&high_quality=1'
    
    # 获取当前语言下的所有知识点并排序
    all_points = KnowledgePoint.objects.filter(
        language=point.language
    ).order_by('difficulty', 'id')  # 按照难度和ID排序
    
    # 查找当前知识点的位置
    point_index = list(all_points.values_list('id', flat=True)).index(point.id)
    
    # 获取前一个和后一个知识点
    prev_point = all_points[point_index - 1] if point_index > 0 else None
    next_point = all_points[point_index + 1] if point_index < len(all_points) - 1 else None
    
    # 获取标签页参数
    current_tab = request.GET.get('tab', 'text')
    
    return render(request, 'learning/knowledge_detail.html', {
        'point': point,
        'progress': progress,
        'prev_point': prev_point,
        'next_point': next_point,
        'video_embed_url': video_embed_url,
        'current_tab': current_tab
    })


@login_required
def mark_completed(request, point_id):
    """标记知识点为已完成"""
    progress = get_object_or_404(
        LearningProgress,
        student=request.user,
        knowledge_point_id=point_id
    )
    progress.completed = True
    progress.mastery_level = 100  # 标记为已完成时掌握度设为100%
    progress.save()
    
    return redirect('knowledge_detail', point_id=point_id)


@login_required
def student_dashboard(request):
    """学生学习首页，完善数据统计"""
    if request.user.role != User.STUDENT:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    completed_points = LearningProgress.objects.filter(
        student=request.user, 
        completed=True
    ).count()
    total_points = KnowledgePoint.objects.count()
    
    all_progress = LearningProgress.objects.filter(
        student=request.user
    )
    if all_progress.exists():
        total_mastery = sum(p.mastery_level for p in all_progress)
        average_mastery = int(total_mastery / all_progress.count())
    else:
        average_mastery = 0
    
    from datetime import datetime, timedelta
    today = timezone.now().date()
    streak = 0
    current_date = today
    
    while True:
        has_activity = LearningProgress.objects.filter(
            student=request.user,
            last_accessed__date=current_date
        ).exists()
        
        if has_activity:
            streak += 1
            current_date = current_date - timedelta(days=1)
        else:
            break
    
    submission_count = Submission.objects.filter(
        student=request.user
    ).count()
    
    mastered_languages = ProgrammingLanguage.objects.filter(
        knowledge_points__learningprogress__student=request.user,
        knowledge_points__learningprogress__completed=True
    ).distinct().count()
    
    recent_progress = LearningProgress.objects.filter(
        student=request.user
    ).select_related('knowledge_point').order_by('-last_accessed')[:5]
    
    learned_languages = ProgrammingLanguage.objects.filter(
        knowledge_points__learningprogress__student=request.user,
        knowledge_points__learningprogress__completed=True
    ).distinct()
    
    student_classes = request.user.enrolled_classes.all()
    pending_assignments = Assignment.objects.filter(
        classes__in=student_classes,
        end_time__gte=timezone.now(),
        start_time__lte=timezone.now()
    ).exclude(
        id__in=AssignmentSubmission.objects.filter(
            student=request.user,
            completed=True
        ).values_list('assignment_id', flat=True)
    ).order_by('end_time')[:3]
    
    recommended_knowledge = Recommender.get_knowledge_recommendations(request.user)
    recommended_questions = Recommender.get_question_recommendations(request.user)
    learning_score = calculate_learning_score(request.user)
    
    skill_gaps = []
    for language in learned_languages:
        gaps = get_skill_gap_analysis(request.user, language.id)
        if gaps:
            skill_gaps.extend(gaps)
    
    learning_plan = Recommender.get_personalized_learning_plan(request.user)
    
    practice_statistics = get_practice_statistics(request.user, days=7)
    language_statistics = get_language_statistics(request.user)
    
    check_and_award_achievements(request.user)
    user_achievements = get_user_achievements(request.user)
    achievement_progress = get_achievement_progress(request.user)
    
    latest_learning_plan = LearningPlan.objects.filter(student=request.user).first()
    
    total_accuracy = 0
    if submission_count > 0:
        correct_count = Submission.objects.filter(
            student=request.user,
            is_correct=True
        ).count()
        total_accuracy = int(correct_count / submission_count * 100)
    
    return render(request, 'learning/student_dashboard.html', {
        'completed_points': completed_points,
        'total_points': total_points,
        'average_mastery': average_mastery,
        'learning_streak': streak,
        'submission_count': submission_count,
        'mastered_languages': mastered_languages,
        'recent_progress': recent_progress,
        'recommended_languages': learned_languages,
        'pending_assignments': pending_assignments,
        'recommended_knowledge': recommended_knowledge,
        'recommended_questions': recommended_questions,
        'learning_score': learning_score,
        'skill_gaps': skill_gaps,
        'learning_plan': learning_plan,
        'practice_statistics': practice_statistics,
        'language_statistics': language_statistics,
        'user_achievements': user_achievements,
        'achievement_progress': achievement_progress,
        'total_accuracy': total_accuracy,
        'latest_learning_plan': latest_learning_plan
    })


@login_required
def teacher_dashboard(request):
    """教师管理首页"""
    if request.user.role != User.TEACHER:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    from django.db.models import Count, Avg
    from datetime import datetime, timedelta
    
    teacher_classes = request.user.classes.all()
    
    classes_count = teacher_classes.count()
    
    assignments = Assignment.objects.filter(teacher=request.user)
    assignments_count = assignments.count()
    
    total_students = 0
    for class_obj in teacher_classes:
        total_students += class_obj.students.count()
    
    submission_count = AssignmentSubmission.objects.filter(
        assignment__in=assignments
    ).count()
    
    pending_submissions = AssignmentSubmission.objects.filter(
        assignment__in=assignments,
        completed=True,
        score=0
    ).select_related('student', 'assignment').order_by('-submitted_at')[:5]
    
    recent_classes = teacher_classes.order_by('-created_at')[:3]
    
    recent_assignments = assignments.order_by('-created_at')[:3]
    
    overall_progress = 0
    if teacher_classes.exists():
        total_students_with_progress = 0
        total_progress = 0
        
        for class_obj in teacher_classes:
            students = class_obj.students.all()
            for student in students:
                student_progress = LearningProgress.objects.filter(
                    student=student
                ).count()
                total_points = KnowledgePoint.objects.count()
                if total_points > 0:
                    progress = student_progress / total_points * 100
                    total_progress += progress
                    total_students_with_progress += 1
        
        if total_students_with_progress > 0:
            overall_progress = int(total_progress / total_students_with_progress)
    
    assignment_completion_rate = 0
    if assignments_count > 0:
        total_expected = 0
        total_completed = 0
        
        for assignment in assignments:
            classes_in_assignment = assignment.classes.count()
            students_in_classes = 0
            for class_obj in assignment.classes.all():
                students_in_classes += class_obj.students.count()
            
            total_expected += students_in_classes
            completed = AssignmentSubmission.objects.filter(
                assignment=assignment,
                completed=True
            ).count()
            total_completed += completed
        
        if total_expected > 0:
            assignment_completion_rate = int(total_completed / total_expected * 100)
    
    submissions_with_score = AssignmentSubmission.objects.filter(
        assignment__in=assignments,
        score__gt=0
    )
    average_score = 0
    if submissions_with_score.exists():
        average_score = submissions_with_score.aggregate(avg=Avg('score'))['avg']
        average_score = int(average_score)
    
    recent_activities = []
    
    for assignment in recent_assignments[:3]:
        recent_activities.append({
            'icon': 'clipboard-list',
            'icon_class': 'bg-info',
            'title': '发布新作业',
            'description': f'发布了作业《{assignment.title}》',
            'time': assignment.created_at
        })
    
    for class_obj in recent_classes[:3]:
        recent_activities.append({
            'icon': 'users',
            'icon_class': 'bg-success',
            'title': '创建新班级',
            'description': f'创建了班级"{class_obj.name}"',
            'time': class_obj.created_at
        })
    
    recent_activities.sort(key=lambda x: x['time'], reverse=True)
    recent_activities = recent_activities[:5]
    
    activity_level = 'low'
    activity_level_display = '较低'
    
    recent_submissions = AssignmentSubmission.objects.filter(
        assignment__in=assignments,
        submitted_at__gte=timezone.now() - timedelta(days=7)
    ).count()
    
    if recent_submissions >= 20:
        activity_level = 'high'
        activity_level_display = '很高'
    elif recent_submissions >= 10:
        activity_level = 'medium'
        activity_level_display = '较高'
    elif recent_submissions >= 5:
        activity_level = 'low'
        activity_level_display = '一般'
    
    return render(request, 'teaching/teacher_dashboard.html', {
        'classes': classes_count,
        'assignments': assignments_count,
        'total_students': total_students,
        'submission_count': submission_count,
        'pending_submissions': pending_submissions,
        'recent_classes': recent_classes,
        'recent_assignments': recent_assignments,
        'recent_activities': recent_activities,
        'overall_progress': overall_progress,
        'assignment_completion_rate': assignment_completion_rate,
        'average_score': average_score,
        'activity_level': activity_level,
        'activity_level_display': activity_level_display
    })


@login_required
def my_classes(request):
    """展示学生已加入的班级"""
    if request.user.role != User.STUDENT:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    classes = request.user.enrolled_classes.all()
    return render(request, 'learning/my_classes.html', {
        'classes': classes
    })


@login_required
def class_detail(request, class_id):
    """展示班级详情"""
    if request.user.role != User.STUDENT:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    class_obj = get_object_or_404(Class, id=class_id)
    # 检查学生是否在班级中
    if request.user not in class_obj.students.all():
        messages.error(request, '您不是该班级的成员')
        return redirect('my_classes')
    
    # 获取班级作业
    assignments = Assignment.objects.filter(classes=class_obj)
    
    return render(request, 'learning/class_detail.html', {
        'class': class_obj,
        'assignments': assignments
    })


@login_required
def my_assignments(request):
    """展示学生的所有作业"""
    if request.user.role != User.STUDENT:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    # 获取学生所在的所有班级
    student_classes = request.user.enrolled_classes.all()
    # 获取这些班级的所有作业
    assignments = Assignment.objects.filter(classes__in=student_classes)
    
    # 获取学生的作业提交情况
    submissions = AssignmentSubmission.objects.filter(
        student=request.user
    )
    submission_status = {
        sub.assignment.id: sub.completed 
        for sub in submissions
    }
    
    return render(request, 'learning/my_assignments.html', {
        'assignments': assignments,
        'submission_status': submission_status
    })


@login_required
def assignment_detail(request, assignment_id):
    """展示作业详情"""
    if request.user.role != User.STUDENT:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    assignment = get_object_or_404(Assignment, id=assignment_id)
    student_classes = request.user.enrolled_classes.all()
    if not assignment.classes.filter(id__in=student_classes.values_list('id', flat=True)).exists():
        messages.error(request, '您没有访问此作业的权限')
        return redirect('my_assignments')
    
    questions = assignment.questions.all()
    
    try:
        submission = AssignmentSubmission.objects.get(
            student=request.user,
            assignment=assignment
        )
        is_submitted = submission.completed
    except AssignmentSubmission.DoesNotExist:
        submission = None
        is_submitted = False
    
    return render(request, 'learning/assignment_detail.html', {
        'assignment': assignment,
        'questions': questions,
        'is_submitted': is_submitted,
        'submission': submission,
        'current_time': timezone.now()
    })


@login_required
def knowledge_graph(request, language_id):
    """展示知识点依赖关系图"""
    language = get_object_or_404(ProgrammingLanguage, id=language_id)
    
    # 获取该语言的所有知识点
    points = KnowledgePoint.objects.filter(language=language)
    
    # 获取知识点间的依赖关系
    dependencies = KnowledgeGraph.objects.filter(
        source_point__in=points,
        target_point__in=points
    )
    
    # 构建节点和边的数据结构
    nodes = []
    for point in points:
        # 获取学习进度
        try:
            progress = LearningProgress.objects.get(
                student=request.user,
                knowledge_point=point
            )
            completed = progress.completed
            mastery = progress.mastery_level
        except LearningProgress.DoesNotExist:
            completed = False
            mastery = 0
        
        nodes.append({
            'id': point.id,
            'title': point.title,
            'difficulty': point.difficulty,
            'completed': completed,
            'mastery': mastery
        })
    
    edges = []
    for dep in dependencies:
        edges.append({
            'source': dep.source_point.id,
            'target': dep.target_point.id,
            'strength': dep.dependency_strength,
            'description': dep.description
        })
    
    return render(request, 'learning/knowledge_graph.html', {
        'language': language,
        'nodes': nodes,
        'edges': edges
    })


@login_required
def learning_path_view(request, language_id):
    """学习路径规划页面"""
    if request.user.role != User.STUDENT:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    language = get_object_or_404(ProgrammingLanguage, id=language_id)
    
    # 获取个性化学习路径
    learning_path = Recommender.get_learning_path(request.user, language_id)
    
    # 获取已掌握的知识点
    completed_points = LearningProgress.objects.filter(
        student=request.user,
        knowledge_point__language=language,
        completed=True
    ).values_list('knowledge_point_id', flat=True)
    
    # 获取正在学习的知识点
    in_progress = LearningProgress.objects.filter(
        student=request.user,
        knowledge_point__language=language,
        completed=False
    ).order_by('-last_accessed')[:5]
    
    context = {
        'language': language,
        'learning_path': learning_path,
        'completed_points': list(completed_points),
        'in_progress': in_progress,
    }
    
    return render(request, 'learning/learning_path.html', context)


@login_required
def weakness_analysis(request, language_id):
    """薄弱点分析页面"""
    if request.user.role != User.STUDENT:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    language = get_object_or_404(ProgrammingLanguage, id=language_id)
    
    # 获取薄弱点分析
    skill_gaps = get_skill_gap_analysis(request.user, language_id)
    
    # 获取用户的错题统计
    wrong_submissions = Submission.objects.filter(
        student=request.user,
        is_correct=False
    ).select_related('question')
    
    # 按题目难度分组统计错误
    difficulty_errors = {}
    for sub in wrong_submissions:
        diff = sub.question.get_difficulty_display()
        if diff not in difficulty_errors:
            difficulty_errors[diff] = 0
        difficulty_errors[diff] += 1
    
    # 获取用户提交但未通过的题目
    pending_questions = Submission.objects.filter(
        student=request.user,
        is_correct=False
    ).values('question__id', 'question__title', 'question__difficulty').distinct()
    
    context = {
        'language': language,
        'skill_gaps': skill_gaps,
        'wrong_submissions': wrong_submissions[:10],
        'difficulty_errors': difficulty_errors,
        'pending_questions': pending_questions,
    }
    
    return render(request, 'learning/weakness_analysis.html', context)


@login_required
def submit_assignment(request, assignment_id):
    """提交作业"""
    if request.user.role != User.STUDENT:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    assignment = get_object_or_404(Assignment, id=assignment_id)
    student_classes = request.user.enrolled_classes.all()
    if not assignment.classes.filter(id__in=student_classes.values_list('id', flat=True)).exists():
        messages.error(request, '您没有提交此作业的权限')
        return redirect('my_assignments')
    
    if assignment.assignment_type == 'question':
        submission, created = AssignmentSubmission.objects.get_or_create(
            student=request.user,
            assignment=assignment,
            defaults={'completed': True}
        )
        
        if not created:
            submission.completed = True
            submission.save()
        
        messages.success(request, '作业提交成功！')
        return redirect('assignment_detail', assignment_id=assignment_id)
    
    if request.method == 'POST':
        submitted_content = request.POST.get('submitted_content', '')
        submitted_attachment = request.FILES.get('submitted_attachment')
        
        submission, created = AssignmentSubmission.objects.get_or_create(
            student=request.user,
            assignment=assignment,
            defaults={
                'completed': True,
                'submitted_content': submitted_content
            }
        )
        
        if not created:
            submission.completed = True
            submission.submitted_content = submitted_content
            if submitted_attachment:
                submission.submitted_attachment = submitted_attachment
            submission.save()
        
        if assignment.assignment_type == 'custom' and submitted_content:
            assignment_requirements = assignment.content or '无具体要求'
            review_result = AliyunLLMService.generate_assignment_review(
                assignment_requirements, 
                submitted_content
            )
            submission.ai_review_result = review_result.get('result', '')
            submission.ai_review_status = review_result.get('status', 'pending')
            submission.ai_reviewed_at = timezone.now()
            if review_result.get('score'):
                submission.score = review_result['score']
            submission.save()
        
        messages.success(request, '作业提交成功！')
        return redirect('assignment_detail', assignment_id=assignment_id)
    
    return render(request, 'learning/submit_assignment.html', {
        'assignment': assignment,
        'current_time': timezone.now()
    })


@login_required
def join_class(request):
    """搜索并加入班级"""
    if request.user.role != User.STUDENT:
        messages.error(request, '没有访问权限')
        return redirect('home')
    
    if request.method == 'POST':
        class_name = request.POST.get('class_name', '').strip()
        teacher_name = request.POST.get('teacher_name', '').strip()
        
        if not class_name:
            messages.error(request, '请输入班级名称')
            return redirect('my_classes')
        
        # 搜索班级
        classes = Class.objects.filter(name__icontains=class_name)
        if teacher_name:
            classes = classes.filter(teacher__username__icontains=teacher_name)
        
        if not classes:
            messages.error(request, '未找到匹配的班级')
            return redirect('my_classes')
        
        # 尝试加入第一个匹配的班级
        class_obj = classes.first()
        
        # 检查是否已经加入
        if request.user in class_obj.students.all():
            messages.error(request, '您已经加入了这个班级')
            return redirect('my_classes')
        
        # 加入班级
        ClassEnrollment.objects.create(user=request.user, class_obj=class_obj)
        messages.success(request, f'成功加入班级 "{class_obj.name}"')
        return redirect('my_classes')
    
    return redirect('my_classes')


@login_required
def generate_learning_plan_api(request):
    """AI生成个性化学习路径API"""
    import logging
    logger = logging.getLogger(__name__)
    
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': '仅支持POST请求'})
    
    try:
        goal = request.POST.get('goal', '').strip()
        
        if not goal:
            return JsonResponse({'success': False, 'error': '请输入学习目标'})
        
        # 获取用户已学习的语言和知识点
        learned_languages = ProgrammingLanguage.objects.filter(
            knowledge_points__learningprogress__student=request.user,
            knowledge_points__learningprogress__completed=True
        ).distinct()
        
        learned_points = LearningProgress.objects.filter(
            student=request.user,
            completed=True
        ).values_list('knowledge_point__title', flat=True)[:10]
        
        # 获取可用的编程语言
        all_languages = ProgrammingLanguage.objects.all()
        
        # 构建prompt
        prompt = f"""Generate learning path with arrows, no analysis.

Goal: {goal}
Learned: {', '.join([l.name for l in learned_languages]) if learned_languages else 'None'}
Known: {', '.join(learned_points) if learned_points else 'None'}
Available: {', '.join([l.name for l in all_languages])}

Output:
-> Learn [topic] - description
-> Learn [topic] - description
-> Learn [topic] - description

Only output path, max 10 items."""
        
        logger.info(f"AI学习路径生成: 用户={request.user.username}, 目标={goal}")
        
        # 调用AI服务
        response = AliyunLLMService.generate_code_feedback(
            code=prompt,
            language='学习规划',
            timeout_seconds=60.0
        )
        
        if not response:
            return JsonResponse({'success': False, 'error': 'AI服务暂时不可用，请稍后重试'})
        
        # 格式化输出
        formatted_plan = response.replace('\n', '<br>')
        
        # 保存到数据库
        LearningPlan.objects.create(
            student=request.user,
            goal=goal,
            plan_content=response
        )
        
        logger.info(f"AI学习路径生成完成")
        
        return JsonResponse({
            'success': True,
            'plan': formatted_plan
        })
        
    except Exception as e:
        logger.error(f"AI学习路径生成失败: {str(e)}")
        return JsonResponse({'success': False, 'error': f'生成失败: {str(e)}'})
