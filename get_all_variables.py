import ast
import _ast 

class Parse():
    def __init__(self, path):

        self.path = path
        self.content = None 
        self.is_func = lambda node : isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        self.is_lambda = lambda node: isinstance(node, ast.Lambda)
        self.is_arg = lambda node: isinstance(node, ast.arg)
        self.is_comp = lambda node: isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp))
        self.is_array = lambda node: isinstance(node, (_ast.Tuple, _ast.List))
        self.is_starred = lambda node: isinstance(node, ast.Starred)
        self.is_name = lambda node: isinstance(node, _ast.Name) and isinstance(node.ctx, ast.Store)

    def parse_code(self):
        with open(self.path, "r") as f:
            content = f.read()
        content = ast.parse(content)
        self.content = content
        return content

    def extract_name(self, node = None,owner = "module"):
        if node is None:
            node = self.content
        names = set()
        
        if self.is_func(node):
            owner = owner + "." + node.name
        
        elif self.is_lambda(node):
            owner = owner + ".<lambda>"
        
        elif self.is_comp(node):
            owner = owner + ".<comprehension>"
        
        if hasattr(node, "targets"):
            for sub_node in node.targets:
                names |= self.extract_name(sub_node, owner)

        elif hasattr(node, "target"):
            node = node.target
            
        if self.is_name(node) :
            names.add((node.id, owner, node.lineno))
        
        elif self.is_arg(node):
            names.add((node.arg, owner))

        elif self.is_array(node) :
            for elt in node.elts:
                names |= self.extract_name(elt, owner)
        
        elif self.is_starred(node):
            names |= self.extract_name(node.value, owner)
        
        for child in ast.iter_child_nodes(node):
            names |= self.extract_name(child, owner)

        return names 
