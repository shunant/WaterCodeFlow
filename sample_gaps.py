
# --- Case 2: non-literal, non-Name slice types ---
h = {"x": "hi"}
suffix = "x"
globals()[f"var_{suffix}"] = 1          # JoinedStr (f-string)
globals()["prefix_" + suffix] = 1       # BinOp
globals()[f"var_{h['x']}"]

def get_key():
    return "k"

globals()[get_key()] = 1                # Call
class Obj:
    attr = "attrkey"

o = Obj()
globals()[o.attr] = 1                   # Attribute

# --- Case 3: aliased globals()/locals() ---
g = globals()
g["aliased_global"] = 1

def use_locals_alias():
    l = locals()
    l["aliased_local"] = 1

# --- Case 4: vars() ---
vars()["via_vars"] = 1

def use_vars_local():
    vars()["via_vars_local"] = 1

# --- Case 5: nested/chained subscript ---
globals()["outer_dict"] = {}
globals()["outer_dict"]["inner_key"] = 1

# --- Case 6: multi-target chained assignment (control case — should work) ---
globals()["chain_a"] = globals()["chain_b"] = 1
