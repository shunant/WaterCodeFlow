import ast
import _ast 

def parse_code(path = "/workspaces/WaterCodeFlow/sample.py"): # change this default path later
    
    with open(path, "r") as f: 
        content = f. read()
    content = ast.parse(content)
     
    return content

def extract_name(node):
    names = set()
    
    if hasattr(node, "targets"):
        for sub_node in node.targets:
            names |= extract_name(sub_node)
    
    elif hasattr(node, "target"):
        node = node.target
        
    
    if isinstance(node, _ast.Name):
        names.add(node.id)

    elif isinstance(node, (_ast.Tuple, _ast.List)) :
        for elt in node.elts:
            names |= extract_name(elt)
    
    elif isinstance(node, ast.Starred):
        names |= extract_target_names(node.value)
    
    for child in ast.iter_child_nodes(node):
        names |= extract_name(child)
    return names 
"""
The function is complete it took me quite a while because i have never worked with ast before 
so first i had to learn what the actual shapes of the ast parsed code is and how to manipulate it 
I looked up a stackoverflow example for it. 
But now its btter than that example as it can extract variables names which occur in walrus or anywhere,
though currently it needs slight tuning to not include the "list" or '__file__'
But once i get that tuning i will make it so that it can detect multiple variables which has same name 
i will look into symtables for it, as from my understanding it can help in the task, or maybe i will try the bigger version of ast, that is asteriod module of python.
"""