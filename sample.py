from math import pi as PI, e as E
counter = 0  # a global variable 


def calculator(y):
    
    result = y*2 
    result+=1  

    return result 

def outer():

    def inner():

        nonlocal x 
        x+=1

    x = 9

    inner()
    inner()

    return x 

def mutate():
    items = []
    items.append(7)
    alias = items 
    alias.append(2)
    items[0] = 989
    return items

def bump():
    global counter 
    counter += 1 
    return counter 

def loop_and_reassign():
    x = "DevilsKiller"
    
    for i in range(3):
        x = i 
    
    return x 

def factorial(n):
    if n == 0:
        return 1 
    else:
        return n * factorial(n - 1)

class Box:
    def __init__(self, v):
        self.v = v
    def grow(self):
        total = self.v 
        total += 10
        return total, self.v 

def gen():
    s = 0 
    for x in range(3): 
        s+=x 
        yield s 

def swap():
    a,b = 1,2 
    b,a = a,b 

    return a,b 

def cleanup():
    # this function was made using ai just being clean abt it 
    tmp = [1,2,3]
    with open(__file__) as fh:
        first = fh.readline()
    
    del tmp 
    return first

def oneliners():
    data = [1,2,3]
    doubeled = [i*2 for i in data]
    f = lambda q: q+1
    z = f(5)
    if (w := len(data)) > 2:
        pass 

    a = 1; a+=1 ; a+=1
    return doubeled,z,w,a

def func_based_init():
    first_var = "c"
    second_var = "d"

    locals()['a'] = 1
    globals()["b"] = 2
    
    locals()[first_var] = 3
    globals()[second_var] = 4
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

def errors():
    try:
        print(counter)
        counter = 0
    except Exception as E:
        print("hello") 
        telangana = 99

def run_all():
    calculator(3)
    outer()
    mutate()
    bump()
    loop_and_reassign()
    factorial(3)
    Box(5).grow()
    list(gen())
    swap()
    cleanup()
    oneliners()
    func_based_init()
    errors()

run_all()
counter+=6