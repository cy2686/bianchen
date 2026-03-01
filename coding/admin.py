from django.contrib import admin
from .models import Question, Submission, WrongAnswer

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('title', 'language', 'difficulty', 'created_by', 'created_at')
    list_filter = ('difficulty', 'language', 'created_at')
    search_fields = ('title', 'description')

@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('student', 'question', 'language', 'is_correct', 'submission_time')
    list_filter = ('is_correct', 'language', 'submission_time')
    search_fields = ('student__username', 'question__title', 'code')

@admin.register(WrongAnswer)
class WrongAnswerAdmin(admin.ModelAdmin):
    list_display = ('student', 'submission', 'error_type', 'created_at')
    list_filter = ('error_type', 'created_at')
    search_fields = ('student__username', 'error_type', 'correction')