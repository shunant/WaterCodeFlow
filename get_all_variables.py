import ast
import _ast 
import symtable

def parse_code(path = "/workspaces/WaterCodeFlow/sample.py"): # change this default path later
    
    with open(path, "r") as f: 
        content = f. read()
    content = ast.parse(content)

     
    return content

def extract_name(node, owner = "module"):

    names = set()
    
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        owner = owner + "." + node.name
    
    elif isinstance(node, ast.Lambda):
        owner = owner + ".<lambda>"
    
    elif isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
        owner = owner + ".<comprehension>"
    
    if hasattr(node, "targets"):
        for sub_node in node.targets:
            names |= extract_name(sub_node, owner)

    elif hasattr(node, "target"):
        node = node.target
        
    
    if isinstance(node, _ast.Name):
        names.add(node.id)
    
    elif isinstance(node, ast.arg):
        names.add(ast.arg)

    elif isinstance(node, (_ast.Tuple, _ast.List)) :
        for elt in node.elts:
            names |= extract_name(elt, owner)
    
    elif isinstance(node, ast.Starred):
        names |= extract_target_names(node.value, owner)
    

    for child in ast.iter_child_nodes(node):
        names |= extract_name(child, owner)

    return names 
