from django.db.models import Count, Q
from .models import KnowledgePoint, LearningProgress, ProgrammingLanguage, KnowledgeGraph, PracticeDuration, Achievement, StudentAchievement
from coding.models import Question, Submission
from accounts.models import User
from datetime import datetime, timedelta
import random

class Recommender:
    LEVEL_DIFFICULTY_MAP = {
        'beginner': (1, 2),
        'intermediate': (2, 3),
        'advanced': (3, 5)
    }
    
    LEVEL_TARGET_DIFFICULTY = {
        'beginner': 2,
        'intermediate': 3,
        'advanced': 5
    }
    
    LEVEL_QUESTION_DIFFICULTY = {
        'beginner': ['basic'],
        'intermediate': ['basic', 'advanced'],
        'advanced': ['advanced', 'practical']
    }
    
    DIFFICULTY_SCORE_MAP = {
        'basic': 1,
        'advanced': 2,
        'practical': 3
    }
    
    @staticmethod
    def get_knowledge_recommendations(user, limit=5):
        learned_point_ids = LearningProgress.objects.filter(
            student=user
        ).values_list('knowledge_point_id', flat=True)
        
        user_level = user.programming_level or 'beginner'
        difficulty_range = Recommender.LEVEL_DIFFICULTY_MAP.get(user_level, (1, 2))
        
        base_query = KnowledgePoint.objects.exclude(
            id__in=learned_point_ids
        )
        
        recommended_points = base_query.filter(
            difficulty__range=difficulty_range
        )
        
        if recommended_points.count() < limit:
            additional_points = base_query.exclude(
                id__in=[p.id for p in recommended_points]
            ).order_by('difficulty')[:limit - recommended_points.count()]
            recommended_points = list(recommended_points) + list(additional_points)
        
        point_heat = {}
        for point in recommended_points:
            heat = LearningProgress.objects.filter(
                knowledge_point=point,
                completed=True
            ).count()
            point_heat[point.id] = heat
        
        if not isinstance(recommended_points, list):
            recommended_points = list(recommended_points)
        
        recommended_points.sort(key=lambda p: point_heat.get(p.id, 0), reverse=True)
        
        return recommended_points[:limit]
    
    @staticmethod
    def get_learning_path(user, language_id, target_level='intermediate'):
        points = KnowledgePoint.objects.filter(
            language_id=language_id
        ).order_by('difficulty')
        
        learned_point_ids = LearningProgress.objects.filter(
            student=user,
            knowledge_point__in=points,
            completed=True
        ).values_list('knowledge_point_id', flat=True)
        
        target_difficulty = Recommender.LEVEL_TARGET_DIFFICULTY.get(target_level, 3)
        
        path = []
        
        basic_points = points.filter(
            difficulty__lte=2
        ).exclude(
            id__in=learned_point_ids
        )
        path.extend(basic_points)
        
        if target_difficulty >= 3:
            intermediate_points = points.filter(
                difficulty=3
            ).exclude(
                id__in=learned_point_ids
            )
            path.extend(intermediate_points)
        
        if target_difficulty >= 4:
            advanced_points = points.filter(
                difficulty__gte=4
            ).exclude(
                id__in=learned_point_ids
            )
            path.extend(advanced_points)
        
        if not path:
            max_learned = LearningProgress.objects.filter(
                student=user,
                knowledge_point__in=points,
                completed=True
            ).aggregate(
                max_diff=Count('knowledge_point__difficulty')
            )['max_diff'] or 1
            
            advanced_points = points.filter(
                difficulty__gt=max_learned
            )
            path.extend(advanced_points)
        
        return path[:10]
    
    @staticmethod
    def get_question_recommendations(user, limit=5):
        answered_question_ids = Submission.objects.filter(
            student=user
        ).values_list('question_id', flat=True)
        
        user_level = user.programming_level or 'beginner'
        recommended_difficulties = Recommender.LEVEL_QUESTION_DIFFICULTY.get(user_level, ['basic'])
        
        base_query = Question.objects.exclude(
            id__in=answered_question_ids
        )
        
        recommended_questions = base_query.filter(
            difficulty__in=recommended_difficulties
        )
        
        if recommended_questions.count() < limit:
            additional_questions = base_query.exclude(
                id__in=[q.id for q in recommended_questions]
            ).order_by('created_at')[:limit - recommended_questions.count()]
            recommended_questions = list(recommended_questions) + list(additional_questions)
        
        user_learned_points = LearningProgress.objects.filter(
            student=user,
            completed=True
        ).values_list('knowledge_point_id', flat=True)
        
        question_scores = {}
        for question in recommended_questions:
            score = 0
            score += Recommender.DIFFICULTY_SCORE_MAP.get(question.difficulty, 1)
            hotness = Submission.objects.filter(
                question=question
            ).count()
            score += min(hotness / 10, 3)
            question_scores[question.id] = score
        
        if not isinstance(recommended_questions, list):
            recommended_questions = list(recommended_questions)
        
        recommended_questions.sort(key=lambda q: question_scores.get(q.id, 0), reverse=True)
        
        return recommended_questions[:limit]
    
    @staticmethod
    def get_personalized_learning_plan(user, duration_days=30):
        learned_progress = LearningProgress.objects.filter(
            student=user,
            completed=True
        )
        learned_point_ids = learned_progress.values_list('knowledge_point_id', flat=True)
        
        all_points = KnowledgePoint.objects.all()
        unlearned_points = all_points.exclude(
            id__in=learned_point_ids
        )
        
        dependency_graph = {}
        for dep in KnowledgeGraph.objects.all():
            if dep.source_point_id not in dependency_graph:
                dependency_graph[dep.source_point_id] = []
            dependency_graph[dep.source_point_id].append(dep.target_point_id)
        
        point_readiness = {}
        for point in unlearned_points:
            dependencies = []
            for source_id, targets in dependency_graph.items():
                if point.id in targets:
                    dependencies.append(source_id)
            
            completed_deps = [dep for dep in dependencies if dep in learned_point_ids]
            readiness = len(completed_deps) / len(dependencies) if dependencies else 1.0
            difficulty_factor = 1.0 / point.difficulty
            score = readiness * 0.7 + difficulty_factor * 0.3
            
            point_readiness[point.id] = {
                'point': point,
                'readiness': readiness,
                'difficulty': point.difficulty,
                'score': score
            }
        
        sorted_points = sorted(
            point_readiness.values(),
            key=lambda x: (-x['score'], x['difficulty'])
        )
        
        plan = []
        total_days = min(duration_days, 90)
        total_points = len(sorted_points)
        
        if total_points == 0:
            return plan
        
        points_per_day = max(1, total_points // total_days)
        if total_points % total_days > 0:
            points_per_day += 1
        
        current_day = 1
        day_points = []
        
        for item in sorted_points:
            day_points.append(item['point'])
            
            if len(day_points) >= points_per_day or current_day == total_days:
                plan.append({
                    'day': current_day,
                    'points': day_points,
                    'total_points': len(day_points)
                })
                day_points = []
                current_day += 1
        
        if day_points:
            plan.append({
                'day': current_day,
                'points': day_points,
                'total_points': len(day_points)
            })
        
        return plan

def calculate_learning_score(user):
    completed_points = LearningProgress.objects.filter(
        student=user,
        completed=True
    ).count()
    
    total_submissions = Submission.objects.filter(
        student=user
    ).count()
    correct_submissions = Submission.objects.filter(
        student=user,
        is_correct=True
    ).count()
    accuracy = correct_submissions / total_submissions if total_submissions > 0 else 0
    
    recent_progress = LearningProgress.objects.filter(
        student=user,
        last_accessed__gte=datetime.now() - timedelta(days=7)
    ).values('last_accessed__date').distinct().count()
    
    score = (
        completed_points * 10 +
        accuracy * 100 +
        recent_progress * 5
    )
    
    return min(score, 1000)

def get_skill_gap_analysis(user, language_id):
    language_points = KnowledgePoint.objects.filter(
        language_id=language_id
    )
    
    if not language_points.exists():
        return []
    
    learned_points = LearningProgress.objects.filter(
        student=user,
        knowledge_point__in=language_points,
        completed=True
    ).values_list('knowledge_point_id', flat=True)
    
    skill_gaps = []
    for difficulty in range(1, 6):
        level_points = language_points.filter(difficulty=difficulty)
        total = level_points.count()
        
        if total > 0:
            completed = level_points.filter(
                id__in=learned_points
            ).count()
            completion_rate = completed / total
            
            if completion_rate < 0.5:
                recommended = level_points.exclude(
                    id__in=learned_points
                )[:3]
                
                skill_gaps.append({
                    'difficulty': difficulty,
                    'completion_rate': completion_rate,
                    'recommended_points': recommended
                })
    
    return skill_gaps

def check_and_award_achievements(user):
    completed_points = LearningProgress.objects.filter(
        student=user,
        completed=True
    ).count()
    
    total_submissions = Submission.objects.filter(
        student=user
    ).count()
    correct_submissions = Submission.objects.filter(
        student=user,
        is_correct=True
    ).count()
    accuracy = (correct_submissions / total_submissions * 100) if total_submissions > 0 else 0
    
    from django.utils import timezone
    today = timezone.now().date()
    streak = 0
    current_date = today
    
    while True:
        has_activity = LearningProgress.objects.filter(
            student=user,
            last_accessed__date=current_date
        ).exists()
        
        if has_activity:
            streak += 1
            current_date = current_date - timedelta(days=1)
        else:
            break
    
    total_duration = PracticeDuration.objects.filter(
        student=user
    ).aggregate(
        total=Sum('duration_minutes')
    )['total'] or 0
    
    learned_languages = ProgrammingLanguage.objects.filter(
        knowledge_points__learningprogress__student=user,
        knowledge_points__learningprogress__completed=True
    ).distinct().count()
    
    earned_achievement_ids = StudentAchievement.objects.filter(
        student=user
    ).values_list('achievement_id', flat=True)
    
    achievements_to_award = []
    
    for achievement in Achievement.objects.all():
        if achievement.id in earned_achievement_ids:
            continue
        
        requirement = achievement.requirement
        req_type = requirement.get('type')
        req_value = requirement.get('value')
        
        should_award = False
        
        if req_type == 'completed_points' and completed_points >= req_value:
            should_award = True
        elif req_type == 'submissions' and total_submissions >= req_value:
            should_award = True
        elif req_type == 'correct_submissions' and correct_submissions >= req_value:
            should_award = True
        elif req_type == 'learning_streak' and streak >= req_value:
            should_award = True
        elif req_type == 'accuracy' and accuracy >= req_value and total_submissions >= 10:
            should_award = True
        elif req_type == 'accuracy_threshold' and accuracy >= req_value and total_submissions >= 10:
            should_award = True
        elif req_type == 'total_duration' and total_duration >= req_value:
            should_award = True
        elif req_type == 'languages' and learned_languages >= req_value:
            should_award = True
        
        if should_award:
            StudentAchievement.objects.create(
                student=user,
                achievement=achievement
            )
            achievements_to_award.append(achievement)
    
    return achievements_to_award

def get_user_achievements(user):
    student_achievements = StudentAchievement.objects.filter(
        student=user
    ).select_related('achievement').order_by('-earned_at')
    
    achievements = []
    for sa in student_achievements:
        achievements.append({
            'id': sa.achievement.id,
            'name': sa.achievement.name,
            'description': sa.achievement.description,
            'icon': sa.achievement.icon,
            'category': sa.achievement.category,
            'points': sa.achievement.points,
            'earned_at': sa.earned_at
        })
    
    return achievements

def get_achievement_progress(user):
    completed_points = LearningProgress.objects.filter(
        student=user,
        completed=True
    ).count()
    
    total_submissions = Submission.objects.filter(
        student=user
    ).count()
    correct_submissions = Submission.objects.filter(
        student=user,
        is_correct=True
    ).count()
    accuracy = (correct_submissions / total_submissions * 100) if total_submissions > 0 else 0
    
    from django.utils import timezone
    today = timezone.now().date()
    streak = 0
    current_date = today
    
    while True:
        has_activity = LearningProgress.objects.filter(
            student=user,
            last_accessed__date=current_date
        ).exists()
        
        if has_activity:
            streak += 1
            current_date = current_date - timedelta(days=1)
        else:
            break
    
    total_duration = PracticeDuration.objects.filter(
        student=user
    ).aggregate(
        total=Sum('duration_minutes')
    )['total'] or 0
    
    learned_languages = ProgrammingLanguage.objects.filter(
        knowledge_points__learningprogress__student=user,
        knowledge_points__learningprogress__completed=True
    ).distinct().count()
    
    earned_count = StudentAchievement.objects.filter(
        student=user
    ).count()
    
    return {
        'completed_points': completed_points,
        'total_submissions': total_submissions,
        'correct_submissions': correct_submissions,
        'accuracy': accuracy,
        'learning_streak': streak,
        'total_duration': total_duration,
        'learned_languages': learned_languages,
        'earned_count': earned_count
    }

def get_practice_statistics(user, days=7):
    from django.db.models import Sum
    from django.utils import timezone
    
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=days)
    
    daily_stats = []
    
    for i in range(days):
        date = start_date + timedelta(days=i)
        
        submissions = Submission.objects.filter(
            student=user,
            submission_time__date=date
        ).count()
        
        correct_count = Submission.objects.filter(
            student=user,
            submission_time__date=date,
            is_correct=True
        ).count()
        
        duration = PracticeDuration.objects.filter(
            student=user,
            date=date
        ).first()
        
        duration_minutes = duration.duration_minutes if duration else 0
        
        daily_stats.append({
            'date': date.strftime('%Y-%m-%d'),
            'submissions': submissions,
            'correct': correct_count,
            'accuracy': (correct_count / submissions * 100) if submissions > 0 else 0,
            'duration': duration_minutes
        })
    
    return daily_stats

def get_language_statistics(user):
    stats = []
    
    languages = ProgrammingLanguage.objects.all()
    
    for language in languages:
        language_points = KnowledgePoint.objects.filter(language=language)
        total_points = language_points.count()
        
        completed = LearningProgress.objects.filter(
            student=user,
            knowledge_point__in=language_points,
            completed=True
        ).count()
        
        submissions = Submission.objects.filter(
            student=user,
            question__language=language
        ).count()
        
        correct = Submission.objects.filter(
            student=user,
            question__language=language,
            is_correct=True
        ).count()
        
        avg_mastery = LearningProgress.objects.filter(
            student=user,
            knowledge_point__in=language_points
        ).aggregate(
            avg=Avg('mastery_level')
        )['avg'] or 0
        
        stats.append({
            'language_id': language.id,
            'language_name': language.name,
            'total_points': total_points,
            'completed_points': completed,
            'completion_rate': (completed / total_points * 100) if total_points > 0 else 0,
            'total_submissions': submissions,
            'correct_submissions': correct,
            'accuracy': (correct / submissions * 100) if submissions > 0 else 0,
            'average_mastery': avg_mastery
        })
    
    return stats

from django.db.models import Sum, Avg
