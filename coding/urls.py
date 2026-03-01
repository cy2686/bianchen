from django.urls import path
from . import views

urlpatterns = [
    path('questions/', views.question_list, name='question_list'),
    path('question/<int:question_id>/', views.coding_page, name='coding_page'),
    path('submit/', views.submit_code, name='submit_code'),
    path('hint/', views.get_hint, name='get_hint'),
]
