from django.urls import path
from . import views

urlpatterns = [
    path('get-feedback/', views.get_code_feedback, name='get_code_feedback'),
    path('get-suggestion/', views.get_code_suggestion, name='get_code_suggestion'),
    path('detect-errors/', views.detect_code_errors, name='detect_code_errors'),
    path('generate-learning-path/', views.generate_learning_path, name='generate_learning_path'),
]