# accounts/models.py
from django.db import models
from django.contrib.auth.models import AbstractUser
import hashlib

class User(AbstractUser):
    STUDENT = 'student'
    TEACHER = 'teacher'
    ADMIN = 'admin'
    
    ROLE_CHOICES = [
        (STUDENT, '学生'),
        (TEACHER, '教师'),
        (ADMIN, '管理员'),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=STUDENT)
    student_id = models.CharField(max_length=20, blank=True, null=True)  # 学号
    major = models.CharField(max_length=100, blank=True, null=True)      # 专业
    teacher_id = models.CharField(max_length=20, blank=True, null=True)  # 工号
    department = models.CharField(max_length=100, blank=True, null=True) # 院系
    programming_level = models.CharField(max_length=50, blank=True, null=True)  # 编程基础水平
    phone = models.CharField(max_length=11, blank=True, null=True)       # 手机号
    avatar = models.CharField(max_length=255, blank=True, null=True)     # 头像路径
   
    
    
class Class(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)  # 新增描述字段
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='classes')
    students = models.ManyToManyField(User, related_name='enrolled_classes', blank=True, through='ClassEnrollment')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class ClassEnrollment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    # 显式指定数据库字段名为 class_id，与原表结构保持一致
    class_obj = models.ForeignKey(
        Class, 
        on_delete=models.CASCADE,
        db_column='class_id'  # 添加这一行
    )
    date_joined = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'accounts_class_students'
        unique_together = ('user', 'class_obj')