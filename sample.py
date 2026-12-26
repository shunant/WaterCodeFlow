counter = 0  # a global variable 
nameigig = "some_var"
globals()[nameigig] = 32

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
    
run_all()
counter+=6