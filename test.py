import ast 
import _ast 
import time

class Parse():
    def __init__(self, path):
        self.path = path
        self.content = None

    def parse_code(self):
        with open(path, "r") as f:
            content = f.read()
        content = ast.parse(content)
        self.content = isinstance(node, _ast.Name)
        return content

    def extract_name(self, node = self.content, owner = "module"):

        names = set()
        
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            owner = owner + "." + node.name
        
        elif isinstance(node, ast.Lambda):
            owner = owner + ".<lambda>"
        
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            owner = owner + ".<comprehension>"
        
        if hasattr(node, "targets"):
            for sub_node in node.targets:
                names |= self.extract_name(sub_node, owner)

        elif hasattr(node, "target"):
            node = node.target
            
        if isinstance(node, _ast.Name):
            names.add(node.id)
        
        elif isinstance(node, ast.arg):
            names.add(ast.arg)

        elif isinstance(node, (_ast.Tuple, _ast.List)) :
            for elt in node.elts:
                names |= self.extract_name(elt, owner)
        
        elif isinstance(node, ast.Starred):
            names |= extract_target_names(node.value, owner)
        
        for child in ast.iter_child_nodes(node):
            names |= self.extract_name(child, owner)

        return names 

######################################################
#                SEPRATION FOR BENCHMARK
#######################################################

class Parse2():
    def __init__(self, path):

        self.path = path
        self.content = None
        self.is_func = lambda node : isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        self.is_lambda = lambda node: isinstance(node, ast.Lambda)
        self.is_arg = lambda node: isinstance(node, ast.arg)
        self.is_comp = lambda node: isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp))
        self.is_array = lambda node: isinstance(node, (_ast.Tuple, _ast.List))
        self.is_starred = lambda node: isinstance(node, ast.Starred)
        self.is_name = lambda node: isinstance(node, _ast.Name)

    def parse_code(self):
        with open(path, "r") as f:
            content = f.read()
        content = ast.parse(content)
        self.content = content
        return content

    def extract_name(self, node = self.content, owner = "module"):

        names = set()
        
        if self.is_func(node):
            owner = owner + "." + node.name
        
        elif is_lambda(node):
            owner = owner + ".<lambda>"
        
        elif self.is_comp(node):
            owner = owner + ".<comprehension>"
        
        if hasattr(node, "targets"):
            for sub_node in node.targets:
                names |= self.extract_name(sub_node, owner)

        elif hasattr(node, "target"):
            node = node.target
            
        if self.is_name(node):
            names.add(node.id)
        
        elif self.is_arg(node):
            names.add(ast.arg)

        elif self.is_array(node) :
            for elt in node.elts:
                names |= self.extract_name(elt, owner)
        
        elif self.is_starred(node):
            names |= extract_target_names(node.value, owner)
        
        for child in ast.iter_child_nodes(node):
            names |= self.extract_name(child, owner)

        return names 

#######################################################
#                SEPRATION FOR BENCHMARK
#######################################################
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

    elif isinstance(node, (ast.arg)):
        names.add(node.arg)

    elif isinstance(node, (_ast.Tuple, _ast.List)) :
        for elt in node.elts:
            names |= extract_name(elt, owner)
    
    elif isinstance(node, ast.Starred):
        names |= extract_target_names(node.value, owner)
    

    for child in ast.iter_child_nodes(node):
        names |= extract_name(child, owner)

    return names 