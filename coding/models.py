from django.db import models
from django.conf import settings
from learning.models import ProgrammingLanguage

class Question(models.Model):
    SIMPLE = 'simple'
    MEDIUM = 'medium'
    HARD = 'hard'
    
    DIFFICULTY_CHOICES = [
        (SIMPLE, '简单'),
        (MEDIUM, '中等'),
        (HARD, '困难'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()  # 题目描述
    language = models.ForeignKey(ProgrammingLanguage, on_delete=models.CASCADE, related_name='questions')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default=SIMPLE)
    example_input = models.TextField(blank=True)
    example_output = models.TextField(blank=True)
    test_cases = models.JSONField()  # 本地测试用例（供大模型评判）
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_questions')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title

class Submission(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='submissions')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='submissions')
    code = models.TextField()
    language = models.ForeignKey(ProgrammingLanguage, on_delete=models.CASCADE)
    is_correct = models.BooleanField(default=False)
    submission_time = models.DateTimeField(auto_now_add=True)
    
    # 预生成的三种反馈
    test_result_analysis = models.TextField(blank=True, default='', help_text='测试用例分析（提交后立即显示）')
    error_analysis = models.TextField(blank=True, default='', help_text='错误分析（点击错误检测按钮后显示）')
    detailed_feedback = models.TextField(blank=True, default='', help_text='详细评估与建议（点击代码反馈按钮后显示）')
    
    def __str__(self):
        return f"{self.student.username} - {self.question.title} - {'Correct' if self.is_correct else 'Incorrect'}"

class WrongAnswer(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='wrong_answers')
    submission = models.ForeignKey(Submission, on_delete=models.CASCADE)
    error_type = models.CharField(max_length=100)
    error_position = models.CharField(max_length=50, blank=True)
    correction = models.TextField()  # 大模型修正建议
    created_at = models.DateTimeField(auto_now_add=True)