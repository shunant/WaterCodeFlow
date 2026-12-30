# sole pourpose of this file is to clean-up and optimize the code i had written in non_instruction_lines.py and instruction_lines.py
# completed the non changing lines funcs soo the only thing remaining is testing
# next is to complete the instructions lines in this
import ast 

class LineFilter():
    def __init__(self, path = "main.py", code_str = None, known_pure_functions = list()):
        self.path = path
        self.code_str = code_str
        self.out_changes = []
        self.out_not_changes = []
        self.source_node = self.parse_code()
        self.known_pure_functions = known_pure_functions # to be changed 
        self._call_resolutions = self._build_call_resolutions(self.source_node)
        self.SAFE_NODES = (
            ast.Expression, ast.Module, 
            ast.Constant, 
            ast.Tuple, ast.List, ast.Set, ast.Dict, 
            ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare,
            ast.IfExp, 
            ast.Add, ast.Sub, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
            ast.LShift, ast.RShift, ast.BitOr, ast.BitXor, ast.BitAnd, ast.MatMult, 
            ast.UAdd, ast.USub, ast.Not, ast.Invert,
            ast.And, ast.Or,
            ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.IsNot,
            ast.In, ast.NotIn,
            ast.Load, 
            ast.Slice, 
            ast.JoinedStr, ast.FormattedValue)

    def parse_code(self):
        self.code_str = self.code_str if self.code_str else open(self.path, "r").read()
        if not self.code_str:
            raise ValueError("Code String and Path both missing")
        return ast.parse(self.code_str)

    def is_leaf(self, node: ast.AST) -> bool:
        return next(ast.iter_child_nodes(node), None) is None
    
    def pure_expression(self, node):
        if isinstance(node, ast.Name) :
            return isinstance(node.ctx, ast.Load)
        
        elif hasattr(node, 'ctx') and isinstance(node.ctx, (ast.Store, ast.Del)):
            return False
        
        elif isinstance(node, ast.Delete):
            return False
        
        elif isinstance(node, (ast.Pass, ast.Import, ast.ImportFrom)): # these are actually safe
            return True
        
        elif isinstance(node, (ast.Module)):
            return all(self.pure_expression(c) for c in node.body)
        elif isinstance(node, self.SAFE_NODES):
            return all(self.pure_expression(c) for c in ast.iter_child_nodes(node)) # a small recursion on these

        elif isinstance(node, ast.Assert):
            test_ok = self.pure_expression(node.test)
            msg_ok = node.msg is None or self.pure_expression(node.msg)
            if test_ok and msg_ok:
                return True
        
        elif isinstance(node, (ast.Subscript, ast.Attribute)):
            if not isinstance(node.ctx, ast.Load):
                return False
            return all(self.pure_expression(c) for c in ast.iter_child_nodes(node)) # check if anything nested has the the capability to change a var

        elif isinstance(node, ast.Call): # to be changed so that it doesnt depend on the id based, instead actually knows the variable
            resolved = self._call_resolutions.get(id(node))
    
            if resolved is None or resolved not in self.known_pure_functions:
                return False
            
            return all(self.pure_expression(c) for c in ast.iter_child_nodes(node))
    
        elif isinstance(node, ast.Starred) and isinstance(node.ctx, ast.Load):
            return all(self.pure_expression(c) for c in ast.iter_child_nodes(node))

        else:
            return all(self.pure_expression(c) for c in ast.iter_child_nodes(node))
        
        return False
    
    def find_pure_expr_lines(self, node):
        
        if isinstance(node, (ast.If, ast.While, ast.For)):
            
            if hasattr(node, "test") and self.pure_expression(node.test): # hasattr because for doesnt have 'test' arg
                self.out_not_changes.append(node.test) # check the expr and the body differently 
            
            for branch in (node.orelse, node.body):
                for n in branch:
                    if self.pure_expression(n):
                        self.out_not_changes.append(n)
                        
        elif isinstance(node, ast.stmt) and self.pure_expression(node):
            self.out_not_changes.append(node)

        if isinstance(node, (ast.stmt, ast.Module)):
            for n in ast.iter_child_nodes(node):
                if n is not None:
                    self.find_pure_expr_lines(n)
        return self.out_not_changes
    
    def _find_funcs(self, node ):
        
        func_defs = []

        if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            func_defs.append(node)

        for n in ast.iter_child_nodes(node):
            func_defs.extend(self._find_funcs(n))

        return func_defs
    
    def _build_call_resolutions(self, node, scopes= None, resolutions = None):
        
        if scopes is None:

            scopes = [{}]
        
        if resolutions is None:
            resolutions = {}
        pushed = False

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            scopes[-1][node.name] = node
            scopes.append({})
            pushed = True
        

        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Name):
            source_name = node.value.id
            resolved_source = None
            for scope in reversed(scopes):
                if source_name in scope:
                    resolved_source = scope[source_name]
                    break
            if resolved_source is not None:
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        scopes[-1][target.id] = resolved_source
            

        if isinstance(node, ast.Call):
            callee = node.func
            name = (
                callee.id if isinstance(callee, ast.Name)
                else callee.attr if isinstance(callee,ast.Attribute)
                else None
            )
            resolved = None

            if name is not None:
                for scope in reversed(scopes):
                    if name in scope:
                        resolved = scope[name]
                        break

            resolutions[id(node)] = resolved
        for child in ast.iter_child_nodes(node):
            self._build_call_resolutions(child, scopes, resolutions)

        if pushed:
            scopes.pop()
        return resolutions

    def find_pure_func(self,node, _first_pass = True):

        for func in self._find_funcs(node):
            
            if func in self.known_pure_functions:    
                continue 
            
            elif self.pure_expression(func):
                self.known_pure_functions.append(func)
        return self.known_pure_functions    
    
    def lines_no_changes(self):
        self.find_pure_func(self.source_node) # run the finding of pure funcs
        #print(self.known_pure_functions) so far its working 
        
        return self.find_pure_expr_lines(self.source_node)
