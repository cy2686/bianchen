# learning/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('languages/', views.main_languages, name='main_languages'),
    path('languages/<int:language_id>/', views.knowledge_points, name='knowledge_points'),
    path('languages/<int:language_id>/graph/', views.knowledge_graph, name='knowledge_graph'),
    path('languages/<int:language_id>/path/', views.learning_path_view, name='learning_path'),
    path('languages/<int:language_id>/analysis/', views.weakness_analysis, name='weakness_analysis'),
    path('points/<int:point_id>/', views.knowledge_detail, name='knowledge_detail'),
    path('points/<int:point_id>/complete/', views.mark_completed, name='mark_completed'),
    path('my-classes/', views.my_classes, name='my_classes'),
    path('my-classes/<int:class_id>/', views.class_detail, name='class_detail'),
    path('my-assignments/', views.my_assignments, name='my_assignments'),
    path('assignments/<int:assignment_id>/', views.assignment_detail, name='assignment_detail'),
    path('assignments/<int:assignment_id>/submit/', views.submit_assignment, name='submit_assignment'),
    path('join-class/', views.join_class, name='join_class'),
    path('api/generate-plan/', views.generate_learning_plan_api, name='generate_learning_plan'),
]