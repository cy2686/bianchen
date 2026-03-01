from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Class

class CustomUserAdmin(UserAdmin):
    # 显示的字段
    list_display = ('username', 'email', 'role', 'is_active', 'date_joined')
    # 可筛选的字段
    list_filter = ('role', 'is_active')
    # 编辑用户时的字段布局
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('个人信息', {'fields': ('email', 'first_name', 'last_name', 'phone')}),
        ('角色信息', {'fields': ('role', 'student_id', 'major', 'teacher_id', 'department')}),
        ('权限', {'fields': ('is_active', 'is_staff', 'is_superuser')}),
        ('日期', {'fields': ('last_login', 'date_joined')}),
    )
    # 创建用户时的字段
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 'role'),
        }),
    )

admin.site.register(User, CustomUserAdmin)
admin.site.register(Class)