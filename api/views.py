from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from .services import AliyunLLMService

@csrf_exempt
def get_code_feedback(request):
    """获取代码反馈的API端点"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            code = data.get('code', '')
            language = data.get('language', '')
            
            if not code:
                return JsonResponse({'error': '代码不能为空'}, status=400)
            
            # 调用阿里云大模型获取反馈
            feedback = AliyunLLMService.generate_code_feedback(code, language)
            
            return JsonResponse({'feedback': feedback})
        except json.JSONDecodeError:
            return JsonResponse({'error': '无效的JSON格式'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': '只支持POST请求'}, status=405)

@csrf_exempt
def get_code_suggestion(request):
    """获取代码智能提示的API端点"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            code = data.get('code', '')
            language = data.get('language', '')
            cursor_position = data.get('cursor_position', 0)
            
            if not code:
                return JsonResponse({'error': '代码不能为空'}, status=400)
            
            # 调用阿里云大模型获取提示
            suggestion = AliyunLLMService.generate_code_suggestion(code, language, cursor_position)
            
            return JsonResponse({'suggestion': suggestion})
        except json.JSONDecodeError:
            return JsonResponse({'error': '无效的JSON格式'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': '只支持POST请求'}, status=405)

@csrf_exempt
def detect_code_errors(request):
    """检测代码错误的API端点"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            code = data.get('code', '')
            language = data.get('language', '')
            
            if not code:
                return JsonResponse({'error': '代码不能为空'}, status=400)
            
            # 调用阿里云大模型检测错误
            error_report = AliyunLLMService.detect_code_errors(code, language)
            
            return JsonResponse({'error_report': error_report})
        except json.JSONDecodeError:
            return JsonResponse({'error': '无效的JSON格式'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': '只支持POST请求'}, status=405)

@csrf_exempt
def generate_learning_path(request):
    """生成个性化学习路径的API端点"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_level = data.get('user_level', 'beginner')
            target_language = data.get('target_language', 'Python')
            learning_goals = data.get('learning_goals', '掌握基础编程技能')
            
            # 调用阿里云大模型生成学习路径
            learning_path = AliyunLLMService.generate_learning_path(user_level, target_language, learning_goals)
            
            return JsonResponse({'learning_path': learning_path})
        except json.JSONDecodeError:
            return JsonResponse({'error': '无效的JSON格式'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': '只支持POST请求'}, status=405)
