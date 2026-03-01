from django.db import models
from django.conf import settings

class ProgrammingLanguage(models.Model):
    name = models.CharField(max_length=50)  # Python/Java/C++
    description = models.TextField(blank=True)
    external_language_code = models.CharField(blank=True, max_length=50, help_text='外部平台语言标识，如leetcode的python3')
    
    def __str__(self):
        return self.name

class KnowledgePoint(models.Model):
    title = models.CharField(max_length=200)
    language = models.ForeignKey(ProgrammingLanguage, on_delete=models.CASCADE, related_name='knowledge_points')
    content = models.TextField()
    video_url = models.URLField(blank=True, null=True)
    difficulty = models.IntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title

class LearningProgress(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='learning_progress')
    knowledge_point = models.ForeignKey(KnowledgePoint, on_delete=models.CASCADE)
    completed = models.BooleanField(default=False)
    last_accessed = models.DateTimeField(auto_now=True)
    mastery_level = models.IntegerField(default=0)
    last_studied = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('student', 'knowledge_point')

class KnowledgeGraph(models.Model):
    source_point = models.ForeignKey(KnowledgePoint, on_delete=models.CASCADE, related_name='dependencies')
    target_point = models.ForeignKey(KnowledgePoint, on_delete=models.CASCADE, related_name='dependents')
    dependency_strength = models.IntegerField(default=1)
    description = models.CharField(max_length=255, blank=True)
    
    class Meta:
        unique_together = ('source_point', 'target_point')
        verbose_name = '知识点依赖关系'
        verbose_name_plural = '知识点依赖关系'

class PracticeDuration(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='practice_durations')
    date = models.DateField()
    duration_minutes = models.IntegerField(default=0)
    questions_attempted = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('student', 'date')

class Achievement(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    icon = models.CharField(max_length=100)  # Font Awesome图标类名
    category = models.CharField(max_length=50)  # 成就类别：knowledge/practice/streak/contribution
    requirement = models.JSONField()  # 达成条件，如{"type": "questions", "value": 10}
    points = models.IntegerField(default=10)  # 成就积分
    
    def __str__(self):
        return self.name

class StudentAchievement(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='achievements')
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE)
    earned_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('student', 'achievement')


class LearningPlan(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='learning_plans')
    goal = models.TextField(help_text='用户的学习目标')
    plan_content = models.TextField(help_text='AI生成的学习路径内容')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.student.username} - {self.goal[:20]}..."