import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bs.settings')
django.setup()

from accounts.models import User
u = User.objects.get(username='admin')
print(f'admin role: {u.role}')
