from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Question, Submission
from learning.models import ProgrammingLanguage
import logging
from api.services import AliyunLLMService

logger = logging.getLogger(__name__)


@login_required
def question_list(request):
    languages = ProgrammingLanguage.objects.all()
    questions = Question.objects.all().order_by('-created_at')
    
    selected_language = request.GET.get('language_id', '')
    selected_difficulty = request.GET.get('difficulty', '')
    
    if selected_language:
        questions = questions.filter(language_id=selected_language)
    
    if selected_difficulty:
        questions = questions.filter(difficulty=selected_difficulty)
    
    context = {
        'questions': questions,
        'languages': languages,
        'selected_language': selected_language,
        'selected_difficulty': selected_difficulty,
    }
    return render(request, 'coding/question_list.html', context)


@login_required
def coding_page(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    languages = ProgrammingLanguage.objects.all()
    
    if request.method == 'GET':
        request.session.pop('submitted_code', None)
        request.session.pop('test_result', None)
        request.session.pop('error_result', None)
        request.session.pop('feedback_result', None)
        request.session.pop('is_correct', None)
        request.session.pop('submission_id', None)
        request.session.pop('hint_result', None)
    
    submitted_code = request.session.get('submitted_code', '')
    test_result = request.session.get('test_result', '')
    error_result = request.session.get('error_result', '')
    feedback_result = request.session.get('feedback_result', '')
    is_correct = request.session.get('is_correct', False)
    submission_id = request.session.get('submission_id', None)
    hint_result = request.session.get('hint_result', '')
    
    context = {
        'question': question,
        'languages': languages,
        'submitted_code': submitted_code,
        'test_result': test_result,
        'error_result': error_result,
        'feedback_result': feedback_result,
        'is_correct': is_correct,
        'submission_id': submission_id,
        'hint_result': hint_result,
    }
    return render(request, 'coding/code_editor.html', context)


@login_required
def get_hint(request):
    if request.method != 'POST':
        return redirect('coding_page', question_id=request.GET.get('question_id', 1))
    
    try:
        question_id = request.POST.get('question_id')
        
        if not question_id:
            return redirect('coding_page', question_id=question_id)
        
        question = get_object_or_404(Question, id=question_id)
        
        logger.info(f"获取提示: 用户={request.user.username}, 题目={question.title}")
        
        hint_prompt = f"""请为以下编程题目提供解题思路提示，只能给出思考方向和知识点，不能给出代码。

题目: {question.title}
题目描述: {question.description}
示例输入: {question.example_input}
示例输出: {question.example_output}

请从以下几个方面给出提示：
1. 解题思路（不要代码）
2. 涉及的核心知识点
3. 关键算法或方法
4. 常见的解决方向

请用简洁清晰的方式回答，不要包含任何代码。"""

        hint_response = AliyunLLMService.generate_code_feedback(
            code=hint_prompt,
            language='解题提示',
            timeout_seconds=120.0
        )
        
        if not hint_response:
            hint_result = "无法获取提示，请稍后重试"
        else:
            hint_result = hint_response
        
        request.session['hint_result'] = hint_result
        
        logger.info(f"提示获取完成")
        
        return redirect('coding_page', question_id=question_id)
        
    except Exception as e:
        logger.error(f"获取提示出错: {str(e)}")
        return redirect('coding_page', question_id=request.POST.get('question_id', 1))


@login_required
def submit_code(request):
    if request.method != 'POST':
        return redirect('coding_page', question_id=request.GET.get('question_id', 1))
    
    try:
        question_id = request.POST.get('question_id')
        code = request.POST.get('code', '')
        language_id = request.POST.get('language')
        
        if not question_id or not code:
            return redirect('coding_page', question_id=question_id)
        
        question = get_object_or_404(Question, id=question_id)
        language = get_object_or_404(ProgrammingLanguage, id=language_id)
        
        logger.info(f"开始评判: 用户={request.user.username}, 题目={question.title}")
        
        test_cases_info = "\n".join([
            f"测试用例 {i+1}:\n  输入: {tc.get('input', '')}\n  期望输出: {tc.get('output', '')}"
            for i, tc in enumerate(question.test_cases)
        ])
        
        prompt = f"""请评判以下{question.title}的代码。

题目描述: {question.description}
示例输入: {question.example_input}
示例输出: {question.example_output}

测试用例:
{test_cases_info}

用户代码:
{code}

请分析并给出:
1. 测试结果（通过/不通过）
2. 错误分析（如有）
3. 代码反馈"""

        llm_response = AliyunLLMService.generate_code_feedback(
            code=prompt,
            language=language.name,
            timeout_seconds=180.0
        )
        
        if not llm_response:
            test_result = "无法获取评判结果，请稍后重试"
            error_result = "系统暂时无法进行分析"
            feedback_result = "请重新提交代码"
            is_correct = False
        else:
            test_result = llm_response
            error_result = ""
            feedback_result = ""
            is_correct = False
            
            if '通过' in llm_response and '未通过' not in llm_response:
                is_correct = True
        
        submission = Submission.objects.create(
            student=request.user,
            question=question,
            code=code,
            language=language,
            is_correct=is_correct,
            test_result_analysis=test_result,
            error_analysis=error_result,
            detailed_feedback=feedback_result
        )
        
        request.session['submitted_code'] = code
        request.session['test_result'] = test_result
        request.session['error_result'] = error_result
        request.session['feedback_result'] = feedback_result
        request.session['is_correct'] = is_correct
        request.session['submission_id'] = submission.id
        
        logger.info(f"提交完成: ID={submission.id}, 通过={is_correct}")
        
        return redirect('coding_page', question_id=question_id)
        
    except Exception as e:
        logger.error(f"提交出错: {str(e)}")
        return redirect('coding_page', question_id=request.POST.get('question_id', 1))
