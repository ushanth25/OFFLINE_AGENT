import ast
import operator
import math
from pathlib import Path
from typing import Dict, Any, List, Optional
from sandbox.docker_runner import DockerSandboxRunner

class CodeTools:
    """
    Code and mathematical calculation tools operating with strict sandboxing.
    """

    @staticmethod
    def run_python_sandboxed(code: str, timeout_seconds: int = 10) -> Dict[str, Any]:
        """
        Runs Python code through the isolated Docker container sandbox.
        """
        return DockerSandboxRunner.run_code(code, language="python", timeout_seconds=timeout_seconds)

    @staticmethod
    def run_code_sandboxed(code: str, language: str = "python", filename: Optional[str] = None, timeout_seconds: int = 10) -> Dict[str, Any]:
        """
        Runs code in Python, Java, C, C++, or JavaScript through the isolated Docker container sandbox.
        """
        return DockerSandboxRunner.run_code(code, language=language, filename=filename, timeout_seconds=timeout_seconds)

    @staticmethod
    def calculate(expression: str) -> Dict[str, Any]:
        """
        Safely evaluates mathematical and numerical expressions using restricted AST parsing.
        Prevents code execution while supporting rich math formulas.
        """
        allowed_operators = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
            ast.FloorDiv: operator.floordiv,
            ast.Mod: operator.mod,
            ast.Pow: operator.pow,
            ast.USub: operator.neg,
            ast.UAdd: operator.pos
        }

        allowed_functions = {
            "sqrt": math.sqrt,
            "sin": math.sin,
            "cos": math.cos,
            "tan": math.tan,
            "log": math.log,
            "log10": math.log10,
            "exp": math.exp,
            "abs": abs,
            "round": round,
            "min": min,
            "max": max,
            "pi": math.pi,
            "e": math.e
        }

        def eval_node(node):
            if isinstance(node, ast.Constant):
                return node.value
            elif isinstance(node, ast.BinOp):
                left = eval_node(node.left)
                right = eval_node(node.right)
                op_type = type(node.op)
                if op_type in allowed_operators:
                    return allowed_operators[op_type](left, right)
                raise ValueError(f"Unsupported operator: {op_type.__name__}")
            elif isinstance(node, ast.UnaryOp):
                operand = eval_node(node.operand)
                op_type = type(node.op)
                if op_type in allowed_operators:
                    return allowed_operators[op_type](operand)
                raise ValueError(f"Unsupported unary operator: {op_type.__name__}")
            elif isinstance(node, ast.Call):
                func_name = node.func.id if isinstance(node.func, ast.Name) else None
                if func_name in allowed_functions:
                    args = [eval_node(arg) for arg in node.args]
                    return allowed_functions[func_name](*args)
                raise ValueError(f"Unsupported function call: {func_name}")
            elif isinstance(node, ast.Name):
                if node.id in allowed_functions:
                    return allowed_functions[node.id]
                raise ValueError(f"Unsupported variable: {node.id}")
            else:
                raise ValueError(f"Unsupported AST node: {type(node).__name__}")

        try:
            clean_expr = expression.strip().replace("^", "**")
            parsed = ast.parse(clean_expr, mode='eval')
            numerical_result = eval_node(parsed.body)
            return {
                "expression": expression,
                "result": numerical_result,
                "status": "SUCCESS"
            }
        except Exception as e:
            return {
                "expression": expression,
                "error": str(e),
                "status": "FAILED"
            }
