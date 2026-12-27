# i would build this code later, first i will make a code which when given a variable.... it actually stops it 
# idk how to use this mmap and other stuff
# so whatever i tried aint working so i think it would be best if i just make it for >128kb for now 
# so this file would be just for static thing, another file for live ones.... 
# this file may be merged with protect_variables.py if i deem the similarity to be too much 
import ast 
BUILTIN_MUTATORS = {
    list: {'append', 'extend', 'insert', 'remove', 'pop', 'clear', 'sort', 'reverse'},
    dict: {'update', 'pop', 'popitem', 'clear', 'setdefault'},
    set: {'add', 'discard', 'remove', 'pop', 'clear', 'update', 'intersection_update',
          'difference_update', 'symmetric_difference_update' },
    }

def infer_literal_type(node):
    if isinstance(node, ast.List):
        return list
    elif isinstance(node, ast.Dict):
        return dict 
    elif isinstance(node, ast.Set):
        return set
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        if node.func.id in ('list', 'dict', 'set', 'tuple'):
            return {'list': list, 'dict': dict, 'set': set, 'tuple': tuple}[node.func.id]
    else:
        return None

def parse_code(path="/workspaces/WaterCodeFlow/sample.py"):
    with open(path, "r") as f:
        content = f.read()
    content = ast.parse(content)
    return content

def is_store_target(node):
    return hasattr(node, 'ctx') and isinstance(node.ctx, ast.Store)

def definitely_changes(node, known_types = None, out = None):
    out = [] if out is None else out 
    known_types = {} if known_types is None else known_types

    if isinstance(node, ast.Assign):
        inferred = infer_literal_type(node.value)
        for target in node.targets:
            if isinstance(target, ast.Name):
                if inferred is not None:
                    known_types[target.id] = inferred
                else:
                    known_types.pop(target.id, None)
            else:
                for n in ast.walk(target):
                    if isinstance(n, ast.Name):
                        known_types.pop(n.id, None)
    

    if is_store_target(node):
        out.append(node)
    elif isinstance(node, ast.NamedExpr):
        out.append(node)
    elif isinstance(node, ast.AugAssign):
        out.append(node)
    elif isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            var_name = func.value.id 
            known = known_types.get(var_name)

            if known is not None and func.attr in BUILTIN_MUTATORS.get(known, set()):
                out.append(node)

    for child in ast.iter_child_nodes(node):
        out.extend(definitely_changes(child, known_types, out))

    return changes


#I just removed the del thing... i dont deem it useful but if it is every necessary check below 
# elif isinstance(node, ast.Del):
#     out.append(node)

## Kinda annoyed at this point ast 