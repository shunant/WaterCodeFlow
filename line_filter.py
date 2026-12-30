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
    
    def find_pure_func(self,node, _first_pass = True):

        for func in self._find_funcs(node):
            
            if func in self.known_pure_functions:    
                continue 
            
            elif self.pure_expression(func):
                self.known_pure_functions.append(func)
        return self.known_pure_functions    
    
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

    def _definitely_changes(self, node, known_types, out):

        if isinstance(node, self.SCOPE_NODES):  # tuple, built once in __init__ — no per-call rebuild
            # fresh, ISOLATED dict: nothing inherited from the enclosing scope.
            # This is exactly what FunctionDef already did; now Lambda and the
            # three comprehension types get the same isolation, so a loop var
            # or param reusing an outer name can never corrupt it. Cheapest
            # possible option — a brand-new empty dict, not a copy of anything.
            inner_known_types = {}

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                body = node.body
            elif isinstance(node, ast.Lambda):
                body = [node.body]  # Lambda.body is a single expr, not a list
            else:
                # GeneratorExp / ListComp / SetComp / DictComp share this shape
                body = [node.elt] if hasattr(node, "elt") else [node.key, node.value]
                body = [b for b in body if b is not None]

            for stmt in body:
                self._definitely_changes(stmt, inner_known_types, out)
            return out

        if isinstance(node, (ast.If, ast.For, ast.While)):

            # The loop/branch's own header can itself contain a store or a
            # mutating call (`for x in range(3):` reassigns x every pass;
            # `for item in cache.pop_all():` mutates cache; `if (y := f()):`
            # or `while q.popleft():` mutate/bind too) — and previously this
            # function only ever recursed into node.body / node.orelse, so
            # none of that was ever visited. Walk the header explicitly,
            # BEFORE the branches (it runs before/around them every pass).
            if isinstance(node, ast.For):
                self._definitely_changes(node.target, known_types, out)
                self._definitely_changes(node.iter, known_types, out)
            else:
                self._definitely_changes(node.test, known_types, out)

            branches = [node.body, node.orelse]
            for branch in branches:
                # ONE dict copy per branch, shared by every statement in it —
                # this is the actual fix for the quadratic slowdown. The old
                # per-statement `dict(known_types)` copied the whole dict once
                # for EVERY statement in the branch instead of once total.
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

        # AugAssign (`counter += 1`) and NamedExpr (`y := f()`) get appended
        # as the whole node below. Their own .target child independently
        # re-satisfies is_store_target, so without this guard the SAME
        # mutation gets reported a second time, one level down, as a bare
        # Name (`counter += 1` AND, separately, `counter`). Track that
        # target so the recursion at the bottom can skip just it — .value
        # still gets walked normally, since it can hide its own mutating
        # call (e.g. `counter += some_list.pop()`).
        already_reported_target = None

        if self.is_store_target(node):
            out.append(node)
        elif isinstance(node, ast.NamedExpr):
            out.append(node)
            already_reported_target = node.target
        elif isinstance(node, ast.AugAssign):
            out.append(node)
            already_reported_target = node.target

        elif isinstance(node, ast.Call):
            func = node.func
            func_attr = getattr(func, "attr", None)

            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                var_name = func.value.id
                known = known_types.get(var_name)
                if known is not None and func_attr in self.BUILTIN_MUTATORS.get(known, set()):
                    out.append(node)

        for child in ast.iter_child_nodes(node):
            if child is already_reported_target:
                continue
            self._definitely_changes(child, known_types, out)

        return out
