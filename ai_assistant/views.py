import json
import uuid
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from api.services import AliyunLLMService
from .models import AIChatRecord
from .navigation import get_navigation_help, format_navigation_response
import logging

logger = logging.getLogger(__name__)

CHAT_SYSTEM_PROMPT = """你是一个专业的编程学习助手，用途是帮助学生解答编程相关的问题。

请遵循以下规则：
1. 回答要简洁明了，优先使用代码示例说明问题
2. 如果遇到超出编程范围的问题，引导用户回到编程学习话题
3. 对于基础概念问题，从简单到复杂逐步解释
4. 不要直接给出完整答案，而是给出思考方向
5. 回答要有教育意义，帮助学生理解原理
6. 如果学生询问如何完成某道题，可以给出思路提示但不给代码
7. 保持友好、耐心的态度
8. 如果学生表现出挫败感，给予鼓励

你的回答应该专业、友好、有帮助。"""


def get_user_role(request):
    """获取用户角色"""
    if request.user.is_authenticated:
        return request.user.role
    return "学生"


@csrf_exempt
@require_http_methods(["POST"])
@login_required
def ai_chat(request):
    """AI全局对话接口"""
    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        conversation_id = data.get('conversation_id', '')
        context_type = data.get('context_type', 'global')
        context_id = data.get('context_id')
        
        if not user_message:
            return JsonResponse({
                'success': False,
                'error': '问题内容不能为空'
            })
        
        logger.info(f"AI对话请求: 用户={request.user.username}, 问题={user_message[:50]}...")
        
        if not conversation_id:
            conversation_id = str(uuid.uuid4())
        
        user_role = get_user_role(request)
        
        nav_info = get_navigation_help(user_message, user_role)
        
        if nav_info:
            nav_response = format_navigation_response(nav_info)
            AIChatRecord.objects.create(
                user=request.user,
                conversation_id=conversation_id,
                user_message=user_message,
                ai_response=nav_response,
                context_type=context_type,
                context_id=context_id,
                token_usage=len(user_message) + len(nav_response)
            )
            
            return JsonResponse({
                'success': True,
                'response': nav_response,
                'conversation_id': conversation_id,
                'chat_id': str(uuid.uuid4()),
                'is_navigation': True
            })
        
        conversation_history = AIChatRecord.objects.filter(
            user=request.user,
            conversation_id=conversation_id
        ).order_by('created_at')[:10]
        
        history_messages = []
        for chat in conversation_history:
            if chat.user_message:
                history_messages.append(f"用户: {chat.user_message}")
            if chat.ai_response:
                history_messages.append(f"助手: {chat.ai_response}")
        
        if context_type == 'global':
            full_prompt = CHAT_SYSTEM_PROMPT + "\n\n"
            if history_messages:
                full_prompt += "对话历史:\n" + "\n".join(history_messages) + "\n\n"
            full_prompt += f"用户当前问题: {user_message}\n\n请回答用户的问题："
        else:
            full_prompt = f"{CHAT_SYSTEM_PROMPT}\n\n"
            if history_messages:
                full_prompt += "对话历史:\n" + "\n".join(history_messages) + "\n\n"
            full_prompt += f"用户当前问题: {user_message}\n\n请回答用户的问题："
        
        ai_response = AliyunLLMService.generate_code_feedback(
            code=full_prompt,
            language='对话',
            timeout_seconds=60.0
        )
        
        chat_record = AIChatRecord.objects.create(
            user=request.user,
            conversation_id=conversation_id,
            user_message=user_message,
            ai_response=ai_response,
            context_type=context_type,
            context_id=context_id,
            token_usage=len(user_message) + len(ai_response)
        )
        
        return JsonResponse({
            'success': True,
            'response': ai_response,
            'conversation_id': conversation_id,
            'chat_id': str(chat_record.id),
            'is_navigation': False
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': '请求数据格式错误'
        })
    except Exception as e:
        logger.error(f"AI对话错误: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': f'服务器错误: {str(e)}'
        })


@login_required
def get_chat_history(request):
    """获取对话历史接口"""
    try:
        conversation_id = request.GET.get('conversation_id', '')
        limit = min(int(request.GET.get('limit', 20)), 100)
        
        if conversation_id:
            chats = AIChatRecord.objects.filter(
                user=request.user,
                conversation_id=conversation_id
            ).order_by('-created_at')[:limit]
        else:
            conversations = AIChatRecord.objects.filter(
                user=request.user
            ).values('conversation_id').distinct()[:20]
            conversation_ids = [c['conversation_id'] for c in conversations]
            
            latest_chats = []
            for conv_id in conversation_ids:
                latest = AIChatRecord.objects.filter(
                    user=request.user,
                    conversation_id=conv_id
                ).order_by('-created_at').first()
                if latest:
                    latest_chats.append(latest)
            
            latest_chats.sort(key=lambda x: x.created_at, reverse=True)
            chats = latest_chats[:limit]
        
        chat_list = [{
            'id': str(chat.id),
            'conversation_id': chat.conversation_id,
            'user_message': chat.user_message,
            'ai_response': chat.ai_response,
            'created_at': chat.created_at.strftime('%Y-%m-%d %H:%M:%S')
        } for chat in chats]
        
        return JsonResponse({
            'success': True,
            'chats': chat_list
        })
        
    except Exception as e:
        logger.error(f"获取对话历史错误: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@csrf_exempt
@require_http_methods(["POST"])
@login_required
def clear_chat_history(request):
    """清除对话历史接口"""
    try:
        data = json.loads(request.body)
        conversation_id = data.get('conversation_id', '')
        
        if conversation_id:
            AIChatRecord.objects.filter(
                user=request.user,
                conversation_id=conversation_id
            ).delete()
        else:
            AIChatRecord.objects.filter(user=request.user).delete()
        
        return JsonResponse({
            'success': True,
            'message': '对话历史已清除'
        })
        
    except Exception as e:
        logger.error(f"清除对话历史错误: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
def get_navigation_info(request):
    """获取页面导航信息接口"""
    try:
        keyword = request.GET.get('keyword', '').strip()
        user_role = get_user_role(request)
        
        if not keyword:
            return JsonResponse({
                'success': False,
                'error': '请提供关键词'
            })
        
        from .navigation import search_pages, get_all_pages_by_role
        
        if keyword == 'all':
            pages = get_all_pages_by_role(user_role)
        else:
            pages = search_pages(keyword, user_role)
        
        return JsonResponse({
            'success': True,
            'pages': pages,
            'user_role': user_role
        })
        
    except Exception as e:
        logger.error(f"获取导航信息错误: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })
