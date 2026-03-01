import subprocess
import sys
import tempfile
import os
import shutil
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class CodeExecutor:
    """简单可靠的代码执行器"""

    @staticmethod
    def execute(language: str, code: str, input_data: str = "") -> dict:
        result = {'success': False, 'output': '', 'error': ''}

        if language == 'Python':
            return CodeExecutor._run_python(code, input_data)
        elif language == 'Java':
            return CodeExecutor._run_java(code)
        elif language == 'C':
            return CodeExecutor._run_c(code)
        else:
            result['error'] = f'不支持的语言: {language}'

        return result

    @staticmethod
    def _run_python(code: str, input_data: str) -> dict:
        """运行 Python 代码"""
        result = {'success': False, 'output': '', 'error': ''}

        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
            f.write(code)
            temp_file = f.name

        try:
            cmd = [sys.executable, '-u', temp_file]
            p = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            stdout, stderr = p.communicate(input=input_data, timeout=10)

            result['output'] = stdout.strip()
            result['error'] = stderr.strip()
            result['success'] = p.returncode == 0 and result['output'] != ''

        except Exception as e:
            result['error'] = str(e)
        finally:
            if os.path.exists(temp_file):
                os.remove(temp_file)

        return result

    @staticmethod
    def _run_java(code: str) -> dict:
        """运行 Java 代码"""
        result = {'success': False, 'output': '', 'error': ''}

        temp_dir = tempfile.mkdtemp()

        try:
            class_name = CodeExecutor._extract_class_name(code)
            logger.info(f"[Java执行] 类名: {class_name}")
            
            java_file = os.path.join(temp_dir, f'{class_name}.java')

            with open(java_file, 'w', encoding='utf-8') as f:
                f.write(code)

            compile_proc = subprocess.run(
                ['javac', java_file],
                capture_output=True,
                timeout=10
            )

            logger.info(f"[Java执行] 编译返回码: {compile_proc.returncode}")

            compile_stdout = compile_proc.stdout or b''
            compile_stderr = compile_proc.stderr or b''

            try:
                compile_stderr = compile_stderr.decode('gbk', errors='replace')
            except:
                compile_stderr = compile_stderr.decode('utf-8', errors='replace')

            if compile_proc.returncode != 0:
                result['error'] = compile_stderr.strip()
                return result

            run_proc = subprocess.run(
                ['java', '-cp', temp_dir, class_name],
                capture_output=True,
                timeout=10
            )

            logger.info(f"[Java执行] 运行返回码: {run_proc.returncode}")
            logger.info(f"[Java执行] stdout 类型: {type(run_proc.stdout)}, 长度: {len(run_proc.stdout) if run_proc.stdout else 0}")
            logger.info(f"[Java执行] stderr 类型: {type(run_proc.stderr)}, 长度: {len(run_proc.stderr) if run_proc.stderr else 0}")
            
            run_stdout = run_proc.stdout or b''
            run_stderr = run_proc.stderr or b''

            logger.info(f"[Java执行] 原始 stdout 字节: {run_stdout}")
            logger.info(f"[Java执行] 原始 stderr 字节: {run_stderr}")

            try:
                run_stdout_str = run_stdout.decode('gbk', errors='replace')
                run_stderr_str = run_stderr.decode('gbk', errors='replace')
            except Exception as decode_err:
                logger.error(f"[Java执行] 解码错误: {decode_err}")
                run_stdout_str = run_stdout.decode('utf-8', errors='replace')
                run_stderr_str = run_stderr.decode('utf-8', errors='replace')
            
            logger.info(f"[Java执行] 解码后 stdout: '{run_stdout_str}'")
            logger.info(f"[Java执行] 解码后 stderr: '{run_stderr_str}'")
            
            result['output'] = run_stdout_str.strip()
            result['error'] = run_stderr_str.strip()
            result['success'] = run_proc.returncode == 0
            
            logger.info(f"[Java执行] 最终output: '{result['output']}'")

        except Exception as e:
            result['error'] = str(e)
            logger.error(f"[Java执行] 异常: {str(e)}")
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

        return result

    @staticmethod
    def _run_c(code: str) -> dict:
        """运行 C 代码"""
        result = {'success': False, 'output': '', 'error': ''}

        temp_dir = tempfile.mkdtemp()

        try:
            c_file = os.path.join(temp_dir, 'main.c')
            exe_file = os.path.join(temp_dir, 'main.exe')

            with open(c_file, 'w', encoding='utf-8') as f:
                f.write(code)

            compile_proc = subprocess.run(
                ['gcc', c_file, '-o', exe_file],
                capture_output=True,
                text=True,
                timeout=10
            )

            if compile_proc.returncode != 0:
                result['error'] = compile_proc.stderr.strip()
                return result

            run_proc = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=10
            )

            result['output'] = run_proc.stdout.strip()
            result['error'] = run_proc.stderr.strip()
            result['success'] = run_proc.returncode == 0

        except Exception as e:
            result['error'] = str(e)
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

        return result

    @staticmethod
    def _extract_class_name(code: str) -> str:
        """从 Java 代码中提取类名"""
        for line in code.split('\n'):
            line = line.strip()
            if 'public class' in line:
                return line.replace('public class', '').replace('{', '').strip()
            elif 'class' in line and 'public' not in line:
                return line.replace('class', '').replace('{', '').strip()
        return 'Main'
