# learning/admin.py
from django.contrib import admin
from .models import ProgrammingLanguage, KnowledgePoint, LearningProgress, LearningPlan

# 注册ProgrammingLanguage模型到管理后台
@admin.register(ProgrammingLanguage)
class ProgrammingLanguageAdmin(admin.ModelAdmin):
    list_display = ('name', 'external_language_code', 'description')  # 列表页显示的字段
    search_fields = ('name',)  # 可搜索的字段

# 可选：注册其他模型（如果需要在后台管理）
@admin.register(KnowledgePoint)
class KnowledgePointAdmin(admin.ModelAdmin):
    list_display = ('title', 'language', 'difficulty')

@admin.register(LearningProgress)
class LearningProgressAdmin(admin.ModelAdmin):
    list_display = ('student', 'knowledge_point', 'completed', 'last_accessed')

@admin.register(LearningPlan)
class LearningPlanAdmin(admin.ModelAdmin):
    list_display = ('student', 'goal', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('student__username', 'goal')