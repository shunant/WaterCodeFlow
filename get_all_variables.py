#todo- After completion of other main modules, this code should be converted to C or Rust.
import ast
import _ast 

import pickle 

def save(var, path="node.pkl"):
    with open(path, "wb") as f:
        pickle.dump(var,f)

class Parse():
    def __init__(self, path):
        self.save = [] # remove
        self.path = path
        self.content = None 
        self.builtin_aliases = {}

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
        self._collect_builtin_aliases(content)
        self.content = content
        return content
    
    def _collect_builtin_aliases(self, node):
        if isinstance(node, ast.Assign):
            if (isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Name)
                    and node.value.func.id in ("globals", "locals", "vars")
                    and not node.value.args and not node.value.keywords):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        self.builtin_aliases[t.id] = node.value.func.id
        for child in ast.iter_child_nodes(node):
            self._collect_builtin_aliases(child)

    def _unwrap_slice(self, slc):
        """Handle pre-3.9 ast.Index wrapper transparently."""
        if slc.__class__.__name__ == "Index":  # ast.Index, removed in 3.9+
            return slc.value
        return slc

    def _resolve_builtin_kind(self, call_or_name_node):
        node = call_or_name_node
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in ("globals", "locals", "vars"):
                return node.func.id
        elif isinstance(node, ast.Name):
            return self.builtin_aliases.get(node.id)
        return None

    def _owner_for_kind(self, kind, owner):
        owner = "module" if kind=="globals" else owner
        return owner 
    
    def is_leaf(self, node):
        return next(ast.iter_child_nodes(node), None) is None
    def _render_attribute_chain(self, node):
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            base = self._render_attribute_chain(node.value)
            return f"{base}.{node.attr}"
        else:

            base = self._handle_dynamic_definition(node, "") 
            return f"{base}.<attr>"
    def _flatten_dynamic_definition(self, node, node_list=None):
        if node_list is None:
            node_list = []

        if isinstance(node, (ast.Name, ast.Attribute, ast.Call)) or self.is_leaf(node):
            node_list.append(node)
            return node_list

        for n in ast.iter_child_nodes(node):
            self._flatten_dynamic_definition(n, node_list)

        return node_list
    
    def _render_call_name(self, call_node):
        func = call_node.func
        if isinstance(func, ast.Name):
            return func.id 
        elif isinstance(func, ast.Attribute):
            return self._render_attribute_chain(func)
        else:
            return "<...>"

    def _handle_dynamic_definition(self, node, kind):
        nodes = self._flatten_dynamic_definition(node)
        final_name = f"<{kind.upper()}>"

        for n in nodes:
            if isinstance(n, ast.Constant):
                final_name +=f".{n.value}"
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                final_name += f".<func({n.name})>"
            elif isinstance(n, ast.Call):
                final_name += f".<func({self._render_call_name(n)})>"
            
            elif isinstance(n, ast.Attribute):
                final_name += f".<attr({self._render_attribute_chain(n)})>"
            elif isinstance(n, ast.Name):
                final_name += f".<var({n.id})>"

        return final_name
    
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
        
        elif isinstance(node, ast.alias):
            name = node.name if node.asname == None else node.asname
            names.add((name, owner))
        
        elif self.is_arg(node):
            names.add((node.arg, owner))

        elif self.is_array(node) :
            for elt in node.elts:
                names |= self.extract_name(elt, owner)

        elif self.is_starred(node):
            names |= self.extract_name(node.value, owner)
        
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for name in node.names:
                names |= self.extract_name(name, owner)

        elif isinstance(node, ast.ExceptHandler):
            save(node)
            print("Saved the node")
        elif isinstance(node, ast.Subscript):

            kind = self._resolve_builtin_kind(node.value)
            if kind is None or not isinstance(node.ctx, ast.Store):
                pass
            else:
                slc = self._unwrap_slice(node.slice)
                name = self._handle_dynamic_definition(slc, kind)
                owner_kind = self._owner_for_kind(kind, owner)
                names.add((name, owner_kind))
                
            ### wrong code below---> commented not deleted because there could be things i could borrow from the code
            # if isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name):
            #     self.save.append(node)
            #     if node.value.func.id == "globals":
                    
            #         if isinstance(node.slice, ast.Constant):
            #             self.save.remove(node) #to remove later 
            #             names.add((node.slice.value, "module"))
            #         elif isinstance(node.slice, ast.Name):
            #             self.save.remove(node)
            #             names.add((node.slice.id+"(globals-def)", "module")) #global-def means defined using globals() and the name of the variable is based upon another variable and thus cannot be gotten
            #     elif node.value.func.id == "locals":
            #         if isinstance(node.slice, ast.Constant):
            #             self.save.remove(node)
            #             names.add((node.slice.value, owner))
            #         elif isinstance(node.slice, ast.Name):
            #             self.save.remove(node)
            #             names.add((node.slice.id+"(locals-def)", owner)) # identical idea as global-def


        for child in ast.iter_child_nodes(node):
            names |= self.extract_name(child, owner)
        return names 
