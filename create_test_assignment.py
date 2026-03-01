import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bs.settings')
django.setup()

from teaching.models import Assignment
from accounts.models import User, Class
from django.utils import timezone
from datetime import timedelta

# 获取一个教师用户
teacher = User.objects.filter(role='teacher').first()
if teacher:
    # 创建一个测试作业
    assignment = Assignment.objects.create(
        title='Python计算器程序作业',
        description='测试自定义作业提交功能',
        teacher=teacher,
        start_time=timezone.now(),
        end_time=timezone.now() + timedelta(days=7),
        assignment_type='custom',
        content='编写计算器程序，用python编写\n\n要求：\n1. 实现加减乘除四种运算\n2. 支持循环输入\n3. 输入q退出程序'
    )
    print(f'作业创建成功！ID: {assignment.id}')
    print(f'作业标题: {assignment.title}')
    print(f'访问地址: /learning/assignments/{assignment.id}/')
else:
    print('没有找到教师用户')
