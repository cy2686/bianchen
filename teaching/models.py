# teaching/models.py
from django.db import models
from django.conf import settings
from accounts.models import Class

class Assignment(models.Model):
    ASSIGNMENT_TYPE_CHOICES = [
        ('question', '题库选题'),
        ('custom', '自定义作业'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='assignments')
    classes = models.ManyToManyField(Class, related_name='assignments')
    questions = models.ManyToManyField('coding.Question', related_name='assignments', blank=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    assignment_type = models.CharField(max_length=20, choices=ASSIGNMENT_TYPE_CHOICES, default='question')
    content = models.TextField(blank=True, help_text='自定义作业的具体要求')
    attachment = models.FileField(upload_to='assignment_attachments/', blank=True, null=True, help_text='作业附件')
    
    def __str__(self):
        return self.title

class AssignmentSubmission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='assignment_submissions')
    completed = models.BooleanField(default=False)
    submission_time = models.DateTimeField(auto_now_add=True)
    score = models.IntegerField(default=0)
    teacher_comment = models.TextField(blank=True)
    graded_at = models.DateTimeField(null=True, blank=True)
    graded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='graded_submissions'
    )
    
    submitted_content = models.TextField(blank=True)
    submitted_attachment = models.FileField(upload_to='submission_attachments/', blank=True, null=True)
    
    ai_review_result = models.TextField(blank=True, help_text='AI评判结果')
    ai_review_status = models.CharField(max_length=20, default='pending', choices=[
        ('pending', '待评判'),
        ('passed', '通过'),
        ('failed', '未通过'),
        ('error', '评判失败'),
    ])
    ai_reviewed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        unique_together = ('assignment', 'student')

class StudentQuestion(models.Model):
    """学生提问模型（答疑系统）"""
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='questions')
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='answered_questions')
    title = models.CharField(max_length=200)
    content = models.TextField()
    code_snippet = models.TextField(blank=True)
    language = models.CharField(max_length=50, blank=True)
    model_answer = models.TextField(blank=True)
    teacher_answer = models.TextField(blank=True)
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title


class TeachingResource(models.Model):
    """教学资源模型"""
    RESOURCE_TYPES = [
        ('video', '视频教程'),
        ('document', '文档资料'),
        ('courseware', '课件PPT'),
        ('other', '其他资源'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    resource_type = models.CharField(max_length=20, choices=RESOURCE_TYPES)
    file = models.FileField(upload_to='teaching_resources/', blank=True, null=True)
    external_url = models.URLField(blank=True, help_text='外部链接（如B站视频）')
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='teaching_resources')
    language = models.ForeignKey('learning.ProgrammingLanguage', on_delete=models.SET_NULL, null=True, blank=True, related_name='resources')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title