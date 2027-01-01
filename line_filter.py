# sole pourpose of this file is to clean-up and optimize the code i had written in non_instruction_lines.py and instruction_lines.py
# completed the non changing lines funcs soo the only thing remaining is testing
# next is to complete the instructions lines in this

import ast 
from collections import ChainMap

class LineFilter():
    def __init__(self, path = "main.py", code_str = None, known_pure_functions = list()):

        self.path = path
        self.BUILTIN_MUTATORS = {
            list: {"append", 'extend', 'insert', 'remove', 'pop', 'clear', 'sort', 'reverse'},
            dict: {'update', 'pop', 'popitem', 'clear', 'setdefault'},
            set: {'and', 'discard', 'remove', 'pop', 'clear', 'update', 'intersection_update', 
                  'difference_update', 'symmetric_difference_update'},
            tuple: set(),
        }
        self.SCOPE_NODES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.GeneratorExp)
        self.code_str = code_str
        self.out_changes = []
        self.out_not_changes = []
        self.source_node = self.parse_code()
        self.known_pure_functions = known_pure_functions # to be changed 
        self._call_resolutions = self._build_call_resolutions(self.source_node)
        self.known_types = {}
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
        
    def lines_no_changes(self):

        self.find_pure_func(self.source_node) # run the finding of pure funcs
        
        return self.find_pure_expr_lines(self.source_node)
    

    def find_pure_expr_lines(self, node):
        
        if isinstance(node, (ast.If, ast.While, ast.For)):
            
            if hasattr(node, "test") and self.pure_expression(node.test): # hasattr because for doesnt have 'test' arg
                if isinstance(node, ast.If):
                    to_append = ast.If(test=node.test,
                        body=[],
                        orelse=[]
                    )
                elif isinstance(node, ast.While):
                    to_append = ast.While(test = node.test,
                        body = [],
                        orelse = []
                    )
                self.out_not_changes.append(to_append)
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
    
    def find_pure_func(self,node, _first_pass = True):

        for func in self._find_funcs(node):
            
            if func in self.known_pure_functions:    
                continue 
            
            elif self.pure_expression(func):
                self.known_pure_functions.append(func)
        return self.known_pure_functions    
    
    def pure_expression(self, node):
        next_chain = []
        current_chain = [node]

        while current_chain:
            for node in current_chain:
                if isinstance(node, ast.Name):
                    if isinstance(node.ctx, ast.Load):

                        continue 

                    else:
                        return False # 1 false means all(list) would be false anyways
                elif hasattr(node, 'ctx') and isinstance(node.ctx, (ast.Store, ast.Del)):
                    return False 
                
                elif isinstance(node, ast.Delete):
                    return False
                elif isinstance(node, (ast.Pass, ast.Import, ast.ImportFrom)):
                    continue 
                
                elif isinstance(node, ast.Module):
                    next_chain.extend([c for c in node.body])
                    continue 

                elif isinstance(node, self.SAFE_NODES):
                    next_chain.extend([c for c in ast.iter_child_nodes(node)])
                    continue 

                elif isinstance(node, ast.Assert):
                    next_chain.extend([node.test,node.msg]) # just append the 2 nodes... if either one is false its false anyways 
                    continue 
                
                elif isinstance(node, (ast.Subscript, ast.Attribute)):
                    
                    if not isinstance(node.ctx, ast.Load):
                        return False
                    
                    next_chain.extend(c for c in ast.iter_child_nodes(node))
                    continue 
                elif isinstance(node, ast.Call): # to be changed so that it doesnt depend on the id based, instead actually knows the variable
                    resolved = self._call_resolutions.get(id(node))

                    if resolved is None or resolved not in self.known_pure_functions:
                        return False
                    next_chain.extend([c for c in ast.iter_child_nodes(node)])
                    continue 

                elif isinstance(node, ast.Starred) and isinstance(node.ctx, ast.Load):
                    next_chain.extend([c for c in ast.iter_child_nodes(node)])
                    continue 
                else:
                    next_chain.extend([c for c in ast.iter_child_nodes(node)])
                    continue 
                #.... code to be continued from here
                return False # if uncaught don't take the risk 
            current_chain=next_chain
            next_chain = []
        return True


    def _find_funcs(self, node ):
        
        func_defs = []

        if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            func_defs.append(node)

        for n in ast.iter_child_nodes(node):
            func_defs.extend(self._find_funcs(n))

        return func_defs
    
    
    def parse_code(self):
        self.code_str = self.code_str if self.code_str else open(self.path, "r").read()
        if not self.code_str:
            raise ValueError("Code String and Path both missing")
        return ast.parse(self.code_str)

    def is_leaf(self, node: ast.AST) -> bool:
        return next(ast.iter_child_nodes(node), None) is None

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

    #########
    def infer_literal_type(self, node, known_types):
        if isinstance(node, ast.List):
            return list
        elif isinstance(node, ast.Dict):
            return dict
        elif isinstance(node, ast.Set):
            return set
        elif isinstance(node, ast.Tuple):
            return tuple
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in ("list", "dict", "set", "tuple"):
                return {"list": list, "dict": dict, "set": set, "tuple": tuple}[node.func.id]
        elif isinstance(node, ast.Name):
            return known_types.get(node.id)
        return None

    def is_store_target(self, node):
        if isinstance(node, ast.Delete):
            return True
        return hasattr(node, "ctx") and isinstance(node.ctx, (ast.Store, ast.Del))

    def collect_ambiguous_assignments(self, stmts, known_types):
        names = set()
        for stmt in stmts:
            for n in ast.walk(stmt):
                if isinstance(n, ast.Assign) and self.infer_literal_type(n.value, known_types) is None:
                    for t in n.targets:
                        for nm in ast.walk(t):
                            if isinstance(nm, ast.Name):
                                names.add(nm.id)
                elif isinstance(n, ast.AnnAssign) and n.value is not None:
                    if self.infer_literal_type(n.value, known_types) is None and isinstance(n.target, ast.Name):
                        names.add(n.target.id)
                elif isinstance(n, (ast.AugAssign, ast.NamedExpr, ast.For)) and isinstance(n.target, ast.Name):
                    names.add(n.target.id)
        return names

    def _set_or_pop(self, name, inferred, known_types):
        if inferred is not None:
            known_types[name] = inferred
        else:
            known_types.pop(name, None)

    def handle_assign_like(self, node, known_types):
        if isinstance(node, ast.Assign):
            inferred = self.infer_literal_type(node.value, known_types)
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self._set_or_pop(target.id, inferred, known_types)
                else:
                    for n in ast.walk(target):
                        if isinstance(n, ast.Name):
                            known_types.pop(n.id, None)
        elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)):
            if node.value is not None and isinstance(node.target, ast.Name):
                self._set_or_pop(node.target.id, self.infer_literal_type(node.value, known_types), known_types)
        elif isinstance(node, (ast.AugAssign, ast.For)):
            if isinstance(node.target, ast.Name):
                known_types.pop(node.target.id, None)

    def definitely_changes(self):
        return self._definitely_changes(self.source_node, self.known_types, self.out_changes)

    def _build_enclosing_func_map(self):
        # maps every line number to the name of the nearest enclosing
        # function/method (or "<module>" if it's at top level), so a flagged
        # node can be reported as "outer.inner (line 18)" instead of just "x".
        line_to_func = {}

        def walk(node, current_name):
            # only claim THIS node's own starting line, not its whole span —
            # otherwise a FunctionDef's range covers its children's lines too,
            # and since it's visited first (pre-order), setdefault would let
            # the parent's name win before any child gets a chance to claim
            # its own line with the correct (nested) function name.
            lineno = getattr(node, "lineno", None)
            if lineno is not None:
                line_to_func.setdefault(lineno, current_name)

            next_name = current_name
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                next_name = f"{current_name}.{node.name}" if current_name != "<module>" else node.name

            for child in ast.iter_child_nodes(node):
                walk(child, next_name)

        walk(self.source_node, "<module>")
        return line_to_func

    def describe(self, node):
        """Human-readable location for a node returned by definitely_changes():
        'funcname (line N): <unparsed source>'. Builds the line->function map
        once per call to lines_no_changes()/definitely_changes() usage in a
        batch of printing, not once per node — call _build_enclosing_func_map()
        yourself and reuse it if you're printing many nodes (see example)."""
        if not hasattr(self, "_enclosing_func_map"):
            self._enclosing_func_map = self._build_enclosing_func_map()
        func_name = self._enclosing_func_map.get(getattr(node, "lineno", None), "<module>")
        return f"{func_name} (line {getattr(node, 'lineno', '?')}): {ast.unparse(node)}"

    def _definitely_changes(self, node, known_types, out):

        if isinstance(node, self.SCOPE_NODES):  # tuple, built once in __init__ — no per-call rebuild
            inner_known_types = {}

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                body = node.body
            elif isinstance(node, ast.Lambda):
                body = [node.body]  # Lambda.body is a single expr, not a list
            else:
                body = [node.elt] if hasattr(node, "elt") else [node.key, node.value]
                body = [b for b in body if b is not None]

            for stmt in body:
                self._definitely_changes(stmt, inner_known_types, out)
            return out

        if isinstance(node, (ast.If, ast.For, ast.While)):

            if isinstance(node, ast.For):
                self._definitely_changes(node.target, known_types, out)
                self._definitely_changes(node.iter, known_types, out)
            else:
                self._definitely_changes(node.test, known_types, out)

            branches = [node.body, node.orelse]
            for branch in branches:
                branch_scope = dict(known_types)
                for stmt in branch:
                    self._definitely_changes(stmt, branch_scope, out)

            for branch in branches:
                for name in self.collect_ambiguous_assignments(branch, known_types):
                    known_types.pop(name, None)

            if isinstance(node, ast.For):
                self.handle_assign_like(node, known_types)
            return out

        self.handle_assign_like(node, known_types)

        # Assign (`x = 9`), AnnAssign (`x: int = 9`), AugAssign (`x += 1`)
        # and NamedExpr (`y := f()`) all get appended as the WHOLE statement
        # below, instead of relying on their .target child to independently
        # match is_store_target one level down — which is what previously
        # gave you only the bare name "x", never the actual line "x = 9".
        # (Assign/AnnAssign didn't match is_store_target at all — that check
        # only fires on something with a .ctx, and Assign/AnnAssign nodes
        # themselves don't have one, only their .target(s) do — so they were
        # never appended as a whole statement before now.)
        #
        # Track whichever target node(s) each one owns so the recursion at
        # the bottom can skip just those — not because they're uninteresting,
        # but to avoid re-reporting the same mutation a second time as a
        # redundant bare name. .value still gets walked normally in every
        # case, since it can hide its own mutating call
        # (e.g. `x = some_list.pop()`, `counter += cache.pop()`).
        already_reported_targets = tuple()

        if isinstance(node, ast.Assign):
            out.append(node)
            already_reported_targets = tuple(node.targets)  # can be >1: a = b = 1
        elif isinstance(node, ast.AnnAssign):
            out.append(node)
            if node.target is not None:
                already_reported_targets = (node.target,)
        
        elif isinstance(node, ast.NamedExpr):
            out.append(node)
            already_reported_targets = (node.target,)

        elif isinstance(node, ast.AugAssign):
            out.append(node)
            already_reported_targets = (node.target,)

        elif self.is_store_target(node):
            out.append(node)

        elif isinstance(node, ast.Call):
            func = node.func
            func_attr = getattr(func, "attr", None)

            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                var_name = func.value.id
                known = known_types.get(var_name)
                if known is not None and func_attr in self.BUILTIN_MUTATORS.get(known, set()):
                    out.append(node)

        for child in ast.iter_child_nodes(node):
            if any(child is t for t in already_reported_targets):
                continue
            self._definitely_changes(child, known_types, out)

        return out