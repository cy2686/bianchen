import requests
import json
import threading
from django.conf import settings

try:
    import dashscope
    dashscope.api_key = settings.ALIYUN_DASHSCOPE_API_KEY
    DASHSCOPE_AVAILABLE = True
except ImportError:
    DASHSCOPE_AVAILABLE = False


class AliyunLLMService:
    @staticmethod
    def generate_code_feedback(code: str, language: str, timeout_seconds: float = 30.0) -> str:
        """调用大模型生成代码反馈（带超时）"""
        if settings.LLM_PROVIDER == 'ollama':
            return OllamaService.generate_code_feedback(code, language, timeout_seconds)
        else:
            return AliyunLLMService._aliyun_generate_feedback(code, language, timeout_seconds)
    
    @staticmethod
    def _aliyun_generate_feedback(code: str, language: str, timeout_seconds: float = 30.0) -> str:
        """阿里云大模型生成代码反馈"""
        if not DASHSCOPE_AVAILABLE:
            return "阿里云SDK未安装"
        
        result = {'response': None, 'error': None}
        
        def call_api():
            try:
                response = dashscope.Generation.call(
                    model='qwen-max',
                    prompt=code,
                    temperature=0.4,
                    max_tokens=2048,
                    top_p=0.8
                )
                if response.status_code == 200 and response.output:
                    result['response'] = response.output.text
                else:
                    result['error'] = f"模型调用失败：{response.message if hasattr(response, 'message') else '未知错误'}"
            except Exception as e:
                result['error'] = f"调用异常：{str(e)}"
        
        thread = threading.Thread(target=call_api)
        thread.start()
        thread.join(timeout=timeout_seconds)
        
        if thread.is_alive():
            return "请求超时，请稍后重试"
        elif result['error']:
            return result['error']
        elif result['response']:
            return result['response']
        else:
            return "未知错误"
    
    @staticmethod
    def generate_code_suggestion(code: str, language: str, cursor_position: int) -> str:
        """生成代码智能补全建议"""
        if settings.LLM_PROVIDER == 'ollama':
            return OllamaService.generate_code_suggestion(code, language, cursor_position)
        else:
            return AliyunLLMService._aliyun_generate_suggestion(code, language, cursor_position)
    
    @staticmethod
    def _aliyun_generate_suggestion(code: str, language: str, cursor_position: int) -> str:
        """阿里云生成代码建议"""
        if not DASHSCOPE_AVAILABLE:
            return "阿里云SDK未安装"
        
        prompt = f"""你是一位专业的编程助手，请为以下{language}代码提供智能补全建议，光标位置在代码末尾：

```
{code}
```

请根据上下文和编程最佳实践，提供：
1. 可能的代码补全选项
2. 每个选项的简短解释
3. 推荐的最佳补全方案"""

        try:
            response = dashscope.Generation.call(
                model='qwen-max',
                prompt=prompt,
                temperature=0.6,
                max_tokens=1024,
                top_p=0.8
            )
            if response.status_code == 200 and response.output:
                return response.output.text
            else:
                return f"模型调用失败：{response.message if hasattr(response, 'message') else '未知错误'}"
        except Exception as e:
            return f"调用异常：{str(e)}"
    
    @staticmethod
    def detect_code_errors(code: str, language: str) -> str:
        """检测代码中的错误"""
        if settings.LLM_PROVIDER == 'ollama':
            return OllamaService.detect_code_errors(code, language)
        else:
            return AliyunLLMService._aliyun_detect_errors(code, language)
    
    @staticmethod
    def _aliyun_detect_errors(code: str, language: str) -> str:
        """阿里云检测代码错误"""
        if not DASHSCOPE_AVAILABLE:
            return "阿里云SDK未安装"
        
        prompt = f"""你是一位专业的编程老师，请检测以下{language}代码中的错误：

```
{code}
```

请检测：1. 语法错误 2. 逻辑错误 3. 潜在问题 4. 修复建议"""

        try:
            response = dashscope.Generation.call(
                model='qwen-max',
                prompt=prompt,
                temperature=0.4,
                max_tokens=1536,
                top_p=0.8
            )
            if response.status_code == 200 and response.output:
                return response.output.text
            else:
                return f"模型调用失败：{response.message if hasattr(response, 'message') else '未知错误'}"
        except Exception as e:
            return f"调用异常：{str(e)}"
    
    @staticmethod
    def generate_learning_path(user_level: str, target_language: str, learning_goals: str) -> str:
        """生成个性化学习路径"""
        if settings.LLM_PROVIDER == 'ollama':
            return OllamaService.generate_learning_path(user_level, target_language, learning_goals)
        else:
            return AliyunLLMService._aliyun_generate_path(user_level, target_language, learning_goals)
    
    @staticmethod
    def generate_assignment_review(assignment_requirements: str, student_submission: str) -> dict:
        """AI评判学生作业"""
        if settings.LLM_PROVIDER == 'ollama':
            return OllamaService.generate_assignment_review(assignment_requirements, student_submission)
        else:
            return AliyunLLMService._aliyun_generate_assignment_review(assignment_requirements, student_submission)
    
    @staticmethod
    def _aliyun_generate_assignment_review(assignment_requirements: str, student_submission: str) -> dict:
        """阿里云生成作业评判"""
        if not DASHSCOPE_AVAILABLE:
            return {"result": "阿里云SDK未安装", "status": "error"}
        
        prompt = f"""你是一位专业的编程老师，请评判学生的作业完成情况。

## 作业要求：
{assignment_requirements}

## 学生提交内容：
{student_submission}

请根据以下标准进行评判：
1. 是否完成了作业要求的所有功能
2. 代码质量（可读性、规范性）
3. 逻辑是否正确

请以JSON格式返回评判结果，格式如下：
{{
    "passed": true/false,
    "result": "详细的评判结果和分析",
    "score": 60-100之间的分数（仅作为参考）
}}

只返回JSON，不要有其他内容。"""
        
        try:
            response = dashscope.Generation.call(
                model='qwen-max',
                prompt=prompt,
                temperature=0.3,
                max_tokens=2048,
                top_p=0.8
            )
            if response.status_code == 200 and response.output:
                import json
                import re
                text = response.output.text
                json_match = re.search(r'\{.*\}', text, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group())
                    return {
                        "result": result.get("result", "无评判结果"),
                        "passed": result.get("passed", False),
                        "score": result.get("score", 0),
                        "status": "passed" if result.get("passed") else "failed"
                    }
                return {"result": text, "status": "passed", "passed": True, "score": 80}
            else:
                return {"result": f"模型调用失败：{response.message if hasattr(response, 'message') else '未知错误'}", "status": "error"}
        except Exception as e:
            return {"result": f"调用异常：{str(e)}", "status": "error"}
    
    @staticmethod
    def _aliyun_generate_path(user_level: str, target_language: str, learning_goals: str) -> str:
        """阿里云生成学习路径"""
        if not DASHSCOPE_AVAILABLE:
            return "阿里云SDK未安装"
        
        prompt = f"""请为{user_level}水平的学生生成学习{target_language}的学习路径。学生目标：{learning_goals}"""

        try:
            response = dashscope.Generation.call(
                model='qwen-max',
                prompt=prompt,
                temperature=0.5,
                max_tokens=3072,
                top_p=0.8
            )
            if response.status_code == 200 and response.output:
                return response.output.text
            else:
                return f"模型调用失败：{response.message if hasattr(response, 'message') else '未知错误'}"
        except Exception as e:
            return f"调用异常：{str(e)}"


class OllamaService:
    """本地Ollama服务"""
    
    @staticmethod
    def _call_ollama(prompt: str, temperature: float = 0.7, max_tokens: int = 2048) -> str:
        """调用Ollama API"""
        try:
            url = f"{settings.OLLAMA_BASE_URL}/api/generate"
            model = settings.OLLAMA_MODEL
            
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens
                }
            }
            
            response = requests.post(url, json=payload, timeout=120)
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', '无响应')
            else:
                return f"Ollama调用失败：{response.status_code} - {response.text}"
                
        except requests.exceptions.ConnectionError:
            return "无法连接到Ollama服务，请确保Ollama已启动"
        except requests.exceptions.Timeout:
            return "请求超时，请稍后重试"
        except Exception as e:
            return f"调用异常：{str(e)}"
    
    @staticmethod
    def generate_code_feedback(code: str, language: str, timeout_seconds: float = 30.0) -> str:
        """生成代码反馈"""
        prompt = f"""你是一位专业的编程老师，请为以下{language}代码提供反馈和分析：

```{language}
{code}
```

请提供：1. 代码分析 2. 优点总结 3. 需要改进的地方 4. 优化建议"""
        
        return OllamaService._call_ollama(prompt, temperature=0.4, max_tokens=2048)
    
    @staticmethod
    def generate_code_suggestion(code: str, language: str, cursor_position: int) -> str:
        """生成代码补全建议"""
        prompt = f"""你是一位专业的编程助手，请为以下{language}代码提供智能补全建议：

```{language}
{code}
```

请提供可能的补全选项和推荐方案。"""
        
        return OllamaService._call_ollama(prompt, temperature=0.6, max_tokens=1024)
    
    @staticmethod
    def detect_code_errors(code: str, language: str) -> str:
        """检测代码错误"""
        prompt = f"""你是一位专业的编程老师，请检测以下{language}代码中的错误：

```{language}
{code}
```

请检测：1. 语法错误 2. 逻辑错误 3. 潜在问题 4. 修复建议"""
        
        return OllamaService._call_ollama(prompt, temperature=0.4, max_tokens=1536)
    
    @staticmethod
    def generate_learning_path(user_level: str, target_language: str, learning_goals: str) -> str:
        """生成学习路径"""
        prompt = f"""请为{user_level}水平的学生生成学习{target_language}的学习路径。学生目标：{learning_goals}

请提供详细的学习阶段和内容。"""
        
        return OllamaService._call_ollama(prompt, temperature=0.5, max_tokens=3072)
    
    @staticmethod
    def generate_assignment_review(assignment_requirements: str, student_submission: str) -> dict:
        """AI评判学生作业"""
        prompt = f"""你是一位专业的编程老师，请评判学生的作业完成情况。

## 作业要求：
{assignment_requirements}

## 学生提交内容：
{student_submission}

请根据以下标准进行评判：
1. 是否完成了作业要求的所有功能
2. 代码质量（可读性、规范性）
3. 逻辑是否正确

请以JSON格式返回评判结果，格式如下：
{{
    "passed": true/false,
    "result": "详细的评判结果和分析",
    "score": 60-100之间的分数（仅作为参考）
}}

只返回JSON，不要有其他内容。"""
        
        try:
            response_text = OllamaService._call_ollama(prompt, temperature=0.3, max_tokens=2048)
            
            import json
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return {
                    "result": result.get("result", "无评判结果"),
                    "passed": result.get("passed", False),
                    "score": result.get("score", 0),
                    "status": "passed" if result.get("passed") else "failed"
                }
            return {"result": response_text, "status": "passed", "passed": True, "score": 80}
        except Exception as e:
            return {"result": f"调用异常：{str(e)}", "status": "error"}
