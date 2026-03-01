import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bs.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

username = 'admin'
email = 'admin@example.com'
password = 'admin123'

if User.objects.filter(username=username).exists():
    print(f"用户 {username} 已存在")
else:
    User.objects.create_superuser(username=username, email=email, password=password)
    print(f"超级用户 {username} 创建成功!")
    print(f"用户名: {username}")
    print(f"密码: {password}")
