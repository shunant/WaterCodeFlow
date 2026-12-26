import protect_variables as pv 

class Level3():
    def __init__(self):
        self.value = 1

class Level2():
    def __init__(self):
        self.child = Level3()
        self.items = {'key': Level3}
        self.seq = [Level3(), Level3()]

class Level1():
    def __init__(self):
        self.child = Level2()
    def make_child(self):
        return Level2()

def callback(action):
    print("Mutation detected:", action)

var = Level1()
var = pv.watch(var, callback)
var.child.child.value = 3

result = var.make_child()
result.child.value = 5

events = []

def callback(action):
    events.append(action)
    print(f"  [beep] action={action!r}")

var = Level1()
var = pv.watch(var,callback)
var.child.child.value+=10
