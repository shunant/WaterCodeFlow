import ast 

_SAFE_NODES = (
    ast.Expression, ast.Module,

    ast.Constant, 
    ast.Tuple, ast.List, ast.Set, ast.Dict,
    ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, 
    ast.IfExp, 
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, 
    ast.LShift, ast.RShift, ast.BitOr, ast.BitXor, ast.BitAnd, ast.MatMult, 
    ast.UAdd, ast.USub, ast.Not, ast.Invert, 
    ast.And, ast.Or, 
    ast.Eq, ast.NotEq, ast.Lt,ast.LtE, ast.Gt, ast.GtE, ast.IsNot, , 
    ast.In, ast.NotIn,
    ast.Load, 
    ast.Slice, 
    ast.JoinedStr, ast.FormattedValue
)

def parse_code(path = "/workspaces/WaterCodeFlow/sample.py"):
    with open(path, "r") as f:
        content = f.read()
    return ast.parse(content)

def _stmt_is_pure(stmt, known_pure_funcs):

    if isinstance(node, ast.Expr):
        return pure_expression(stmt.value, known_pure_funcs)

    if isinstance(stmt, ast.Pass):
        return True
    
    if isinstance(stmt, ast.Assert):
        test_ok = pure_expression(stmt.test, known_pure_funcs)
        msg_ok = stmt.msg is None or pure_expression(stmt.msg, known_pure_funcs)
        return (test_ok and msg_ok)
    
    if isinstance(stmt, ast.Return):
        return stmt.value is None or pure_expression(stmt.value, known_pure_funcs)
    
    if isinstance(stmt, (ast.If, ast.For, ast.While)):
        test_expr = getattr(stmt, "test", None)
        if test_expr is None:
            test_expr = getattr(stmt, "iter", None)
        if test_expr is not None and not pure_expression(test_expr, known_pure_funcs):
            return False
        branches = [stmt.value, stmt.body]
        return all(_stmt_is_pure(s, known_pure_funcs) for branch in branches for s in branch)

    return False
    
def find_pure_func(node, initial_pure_func = frozenset(), first_pass = True, max_tries = 10):
    funcdefs = {}

    for node in ast.walk(tree):
        if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            funcdefs[node.name] = node
    
    known_pure = set(initial_pure_func)
    for _ in range(max_tries):
        added = False
        for name, fn in funcdefs.items():
            if name in known_pure:
                continue 
            if all(_stmt_is_pure(s, known_pure) for s in fn.body):
                known_pure.add(name)
                added = True
        if not added:
            break
        

    return known_pure

def pure_expressions(node, known_pure_functions = frozenset()):

    if isinstance(node, ast.Name):
        return isinstance(node.ctx, ast.Load)
    
    elif isinstance(node, _SAFE_NODES):
        return all(pure_expression(c, known_pure_funcs)
                    for c in ast.iter_child_nodes(node))

    elif isinstance(node, ast.Assert):
        test_ok = pure_expression(node.test, known_pure_func)
        msg_ok = node.msd is None or pure_expression(node.msg, known_pre_func)
        if test_ok and msg_ok:
            out.append(node)
        return out 

    elif isinstance(node, (ast.Subscript, ast.Atrribute)):
        if not isinstance(node, ast.Load):
            return False 
        return all(pure_expressions(c, known_pure_functions) for c in ast.iter_child_nodes(node))
    
    elif isinstance(node, ast.Call):
        callee = node.func
        name = callee.id if isinstance(callee, ast.Name) else  (
               callee.attr if isinstance(callee, ast.Attribute) else None)
        if name not in known_pure_functions:
            return False
        return all(pure_expressions(c, known_pure_functions) for c in ast.iter_child_nodes(node))


    if (hasattr(node, "ctx") and isinstance(node.ctx, ast.Load)):
        return True
    
    return False

def definitely_not_changes(node, out = None):
    out = out if out is not None else []
    if isinstance(node, (ast.Pass, ast.Expr, ast.Assert, ast.Import, ast.ImportFrom)):
        out.append(node)
    elif pure_expression_node(node):
        out.append(node)
    for n in ast.iter_child_nodes(node):
        out.extend(definitely_not_changes(n))
    return out 