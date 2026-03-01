# bs/accounts/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('password-reset/', views.password_reset_request, name='password_reset'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/change-password/', views.change_password, name='change_password'),
    path('profile/upload-avatar/', views.upload_avatar, name='upload_avatar'),
    
    # Admin routes
    path('management/', views.admin_dashboard, name='admin_dashboard'),
    path('management/teachers/', views.manage_teachers, name='manage_teachers'),
    path('management/students/', views.manage_students, name='manage_students'),
    path('management/user/create/', views.create_user, name='create_user'),
    path('management/user/<int:user_id>/edit/', views.edit_user, name='edit_user'),
    path('management/user/<int:user_id>/delete/', views.delete_user, name='delete_user'),
    
    # Knowledge management
    path('management/knowledge/', views.manage_knowledge_points, name='manage_knowledge_points'),
    path('management/knowledge/create/', views.create_knowledge_point, name='create_knowledge_point'),
    path('management/knowledge/<int:point_id>/edit/', views.edit_knowledge_point, name='edit_knowledge_point'),
    path('management/knowledge/<int:point_id>/delete/', views.delete_knowledge_point, name='delete_knowledge_point'),
    
    # Question management
    path('management/questions/', views.manage_questions, name='manage_questions'),
    path('management/question/create/', views.create_question, name='create_question'),
    path('management/question/<int:question_id>/edit/', views.edit_question, name='edit_question'),
    path('management/question/<int:question_id>/delete/', views.delete_question, name='delete_question'),
]
