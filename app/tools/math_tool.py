import ast
import operator
from .base import Tool


class MathTool(Tool):
    name = "MathTool"
    description = "Safely evaluate arithmetic expressions"
    input_schema = {"expression": "string"}

    operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
    }

    def _eval(self, node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.BinOp):
            op = self.operators.get(type(node.op))
            if not op:
                raise ValueError("Unsupported operator")
            return op(self._eval(node.left), self._eval(node.right))
        raise ValueError("Invalid expression")

    def run(self, arguments):
        """Execute arithmetic expression evaluation.
        
        Args:
            arguments: Dict with 'expression' key
            
        Returns:
            Dict with 'result' key containing the calculated value
            
        Raises:
            ValueError: If expression is invalid or evaluation fails
        """
        expr = arguments.get("expression", "").strip()
        if not expr:
            raise ValueError("expression is required and cannot be empty")

        try:
            tree = ast.parse(expr, mode="eval")
        except SyntaxError as e:
            raise ValueError(f"Invalid expression syntax: {str(e)}")
        
        try:
            result = self._eval(tree.body)
            return {"result": result}
        except ZeroDivisionError:
            raise ValueError("Division by zero")
        except Exception as e:
            raise ValueError(f"Evaluation error: {str(e)}")
