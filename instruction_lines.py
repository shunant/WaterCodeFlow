import ast 

BUILTIN_MUTATORS = {
    list: {'append', 'extend', 'insert', 'remove', 'pop', 'clear', 'sort', 'reverse'},
    dict: {'update', 'pop', 'popitem', 'clear', 'setdefault'},
    set: {'add', 'discard', 'remove', 'pop', 'clear', 'update', 'intersection_update',
    'difference_update', 'symmetric_difference_update'},
    tuple: set()
}

SCOPE_NODES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.GeneratorExp)

def infer_literal_type(node, known_types):
    if isinstance(node, ast.List):
        return list 
    elif isinstance(node, ast.Dict):
        return dict
    elif isinstance(node, ast.Set):
        return set
    elif isinstance(node, ast.Tuple):
        return tuple

    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        if node.func.id in ("list", 'dict', 'set', 'tuple'):
            return {'list':list, 'dict': dict, 'set': set, 'tuple': tuple}[node.func.id]
    elif isinstance(node, ast.Name):
        return known_types.get(node.id)
    return None

def parse_code(path = "/workspaces/WaterCodeFlow/sample.py"):
    with open(path, "r") as f:
        content = f.read()
    return ast.parse(content)

def is_store_target(node):
    if isinstance(node, ast.Delete):
        return True
    return hasattr(node, 'ctx') and isinstance(node.ctx, (ast.Store, ast.Del))

def collect_ambiguous_assignments(stmts):
    names = set()
    for stmt in stmts:
        for n in ast.walk(stmt):
            if isinstance(n, ast.Assign) and infer_literal_type(n.value, {}) is None:
                for t in n.targets:
                    for nm in ast.walk(t):
                        if isinstance(nm, ast.Name):
                            names.add(nm.id)
            elif isinstance(n, ast.AnnAssign) and n.value is not None:
                if infer_literal_type(n.value, {}) is None and isinstance(n.target, ast.Name):
                    names.add(n.target.id)
                elif isinstance(n, (ast.AugAssign, ast.NamedExpr, ast.For)) and isinstance(n.target, ast.Name):
                    names.add(n.target.id)
    return names

def _set_or_pop(name, inferred, known_types):
    if inferred is not None:
        known_types[name] = inferred
    else: 
        known_types.pop(name, None)

def handle_assign_like(node, known_types):
    if isinstance(node, ast.Assign):
        inferred = infer_literal_type(node.value, known_types)
        for target in node.targets:
            if isinstance(target, ast.Name):
                _set_or_pop(target.id, inferredm known_types)
            else:
                for n in ast.walk(target):
                    if isinstance(n, ast.Name):
                        known_types.pop(n.id, None)
    elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)):
        if node.value is not None and isinstance(node.target, ast.Name):
            _set_or_pop(node.target.id, infer_literal_type(node.value, known_types), known_types)
    elif isinstance(node, (ast.AugAssign, ast.For)):
        if isinstance(node.target, ast.Name):
            known_types.pop(node.target.id, None)

def definitely_changes(node, known_types=None, out=None):
    out = [] if out is None else out 
    known_types = {} if known_types is None else known_types

    if isinstance(node, SCOPE_NODES):
        inner_known_types = {}
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
        else: 
            body = [node.elt] if hasattr(node, 'elt') else [node.key, node.value]
            body = [b for b in body if b is not None]
        for stmt in body:
            definitely_changes(stmt, inner_known_types, out)
        return out 
    
    if isinstance(node, (ast.If, ast.For, ast.While)):
        
        if isinstance(getattr(node, "test", None), ast.NamedExpr): # since the code doesnt mind about the test prt of the node... i have to manually add it
            out.append(node.test)
        branches = [node.body, node.orelse]
        for branch in branches:
            definitely_changed_body(branch, dict(known_types), out)
        for branch in branches:
            for name in collect_ambiguous_assignments(branch):
                known_types.pop(name, None)
        if isinstance(node, ast.For):
            handle_assign_like(node, known_types)
        return out 
    
    handle_assign_like(node, known_types)

    if is_store_target(node):
        out.append(node)
    elif isinstance(node, ast.NamedExpr):
        out.append(node)
    elif isinstance(node, ast.AugAssign):
        out.append(node)

    elif isinstance(node, ast.Call):
        func = node.func 
        func_attr = func.attr
        
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            var_name = func.value.id
            known = known_types.get(var_name)
            if known is not None and func_attr in BUILTIN_MUTATORS.get(known, set()):
                out.append(node)
    
    for child in ast.iter_child_nodes(node):
        definitely_changes(child, known_types, out)
    
    return out 

def definitely_changed_body(stmts, known_types, out):
    for stmt in stmts:
        definitely_changes(stmt, known_types, out)