import ast 
SAVED = []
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
    ast.Eq, ast.NotEq, ast.Lt,ast.LtE, ast.Gt, ast.GtE, ast.IsNot, 
    ast.In, ast.NotIn,
    ast.Load, 
    ast.Slice, 
    ast.JoinedStr, ast.FormattedValue
)

def parse_code(path = "/workspaces/WaterCodeFlow/sample.py"):
    with open(path, "r") as f:
        content = f.read()
    return ast.parse(content)

def is_leaf(node: ast.AST) -> bool:
    return next(ast.iter_child_nodes(node), None) is None

def deep_all(data):
    if isinstance(data, (list, tuple, set)):
        return all(deep_all(item) for item in data)
    if isinstance(data, dict):
        return all(deep_all(val) for val in data.values())
    return bool(data)

def _stmt_is_pure(stmt, known_pure_funcs, out = None):
    out = [] if out is None else out
    if isinstance(stmt, ast.Expr):
        return pure_expressions(stmt.value, known_pure_funcs)

    if isinstance(stmt, ast.Pass):
        return True
    
    if isinstance(stmt, ast.Assert):
        test_ok = pure_expressions(stmt.test, known_pure_funcs)
        msg_ok = stmt.msg is None or pure_expressions(stmt.msg, known_pure_funcs)
        return (test_ok and msg_ok)
    
    if isinstance(stmt, ast.Return):
        return stmt.value is None or pure_expressions(stmt.value, known_pure_funcs)
    
    if isinstance(stmt, (ast.If, ast.For, ast.While)):
        try:
            if isinstance(stmt, ast.For):
                return False
            test_expr = getattr(stmt, "test", None)
            if pure_expressions(test_expr, known_pure_funcs):
                out.append(stmt)            
            SAVED.append((test_expr, stmt))
        
        finally:
            for branch in (stmt.orelse, stmt.body):
                for s in branch:
                    res =  _stmt_is_pure(s, known_pure_funcs, out)
                    if res:
                        out.append(s)
                    
    if not is_leaf(stmt):
        return all(_stmt_is_pure(node, known_pure_funcs) for node in ast.iter_child_nodes(stmt))
    return False

def find_pure_func(node, initial_pure_func = frozenset(), first_pass = True, max_tries = 10):
    funcdefs = {}

    for n in ast.walk(node):
        if isinstance(n, (ast.AsyncFunctionDef, ast.FunctionDef)):
            funcdefs[n.name] = n
    
    known_pure = set(initial_pure_func)
    for _ in range(max_tries):
        added = False
        for name, fn in funcdefs.items():
            if name in known_pure:
                continue 
            if all([_stmt_is_pure(s, known_pure) for s in fn.body]):
                known_pure.add(name)
                added = True
        if not added:
            break

    return known_pure

def pure_expressions(node, known_pure_functions = frozenset()):

    
    if isinstance(node, ast.Name):
        return isinstance(node.ctx, ast.Load)
    
    elif isinstance(node, (ast.Pass, ast.Expr, ast.Assert, ast.Import, ast.ImportFrom)):
        return True
    elif isinstance(node, _SAFE_NODES):
        return all(pure_expressions(c, known_pure_functions)
                    for c in ast.iter_child_nodes(node))

    elif isinstance(node, ast.Assert):
        test_ok = pure_expressions(node.test, known_pure_funcs)
        msg_ok = node.msd is None or pure_expressions(node.msg, known_pre_func)
        if test_ok and msg_ok:
            out.append(node)
        return out 

    elif isinstance(node, (ast.Subscript, ast.Attribute)):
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

def definitely_not_changes(node, out=None, known_pure_funcs=None):
    
    if known_pure_funcs is None:
        known_pure_funcs = find_pure_func(node)
    
    
    if out is None:
        out = []

    if isinstance(node, ast.stmt) and _stmt_is_pure(node, known_pure_funcs, out):
        out.append(node)
        return out

    for n in ast.iter_child_nodes(node):
        definitely_not_changes(n, out, known_pure_funcs)  
    return out