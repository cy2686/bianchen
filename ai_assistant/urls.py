from django.urls import path
from . import views

app_name = 'ai_assistant'

urlpatterns = [
    path('chat/', views.ai_chat, name='ai_chat'),
    path('chat/history/', views.get_chat_history, name='chat_history'),
    path('chat/clear/', views.clear_chat_history, name='clear_chat'),
    path('navigation/', views.get_navigation_info, name='navigation'),
]
