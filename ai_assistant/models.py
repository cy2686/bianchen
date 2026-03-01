from django.db import models
import uuid

class AIChatRecord(models.Model):
    CONTEXT_GLOBAL = 'global'
    CONTEXT_KNOWLEDGE = 'knowledge'
    CONTEXT_EXERCISE = 'exercise'
    
    CONTEXT_CHOICES = [
        (CONTEXT_GLOBAL, '全局对话'),
        (CONTEXT_KNOWLEDGE, '知识点上下文'),
        (CONTEXT_EXERCISE, '练习题上下文'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='ai_chats')
    conversation_id = models.CharField(max_length=36, blank=True, null=True)
    user_message = models.TextField(verbose_name='用户问题')
    ai_response = models.TextField(verbose_name='AI回答', blank=True, null=True)
    context_type = models.CharField(max_length=20, choices=CONTEXT_CHOICES, default=CONTEXT_GLOBAL)
    context_id = models.IntegerField(blank=True, null=True, verbose_name='上下文ID')
    token_usage = models.IntegerField(default=0, verbose_name='Token使用量')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'AI对话记录'
        verbose_name_plural = 'AI对话记录'
    
    def __str__(self):
        return f"{self.user.username} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
