from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path('classes/', views.class_management, name='class_management'),
    path('classes/create/', views.create_class, name='create_class'),
    path('classes/<int:class_id>/edit/', views.edit_class, name='edit_class'),
    path('classes/<int:class_id>/delete/', views.delete_class, name='delete_class'),
    path('classes/<int:class_id>/students/', views.class_students, name='class_students'),
    path('classes/<int:class_id>/add-student/', views.add_student_to_class, name='add_student_to_class'),
    path('classes/<int:class_id>/statistics/', views.class_statistics, name='class_statistics'),
    path('assignments/', views.assignment_management, name='assignment_management'),
    path('assignments/create/', views.create_assignment, name='create_assignment'),
    path('assignments/<int:assignment_id>/edit/', views.edit_assignment, name='edit_assignment'),
    path('assignments/<int:assignment_id>/delete/', views.delete_assignment, name='delete_assignment'),
    path('assignments/<int:assignment_id>/submissions/', views.assignment_submissions, name='assignment_submissions'),
    path('submissions/<int:submission_id>/grade/', views.grade_submission, name='grade_submission'),
    path('resources/', views.resource_management, name='resource_management'),
    path('resources/upload/', views.upload_resource, name='upload_resource'),
    path('resources/<int:resource_id>/delete/', views.delete_resource, name='delete_resource'),
    path('ai-gen-questions/', views.ai_generate_questions, name='ai_generate_questions'),
    path('ai-gen-lesson/', views.ai_generate_lesson_plan, name='ai_generate_lesson_plan'),
    path('quick-gen-questions/', views.quick_generate_questions, name='quick_generate_questions'),
    path('export-questions/', views.export_questions, name='export_questions'),
]