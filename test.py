import ast
from intruction_lines import definitely_changes

def line_of(node):
    return getattr(node, 'lineno', '?')


def test(name, code, expect_describe):
    print(f"\n=== {name} ===")
    print(code.strip())
    tree = ast.parse(code)
    out = definitely_changes(tree)
    lines = sorted(set(line_of(n) for n in out))
    print("Flagged lines:", lines)
    print("Expectation:", expect_describe)

# --- Case 1: branch invalidation (basic) ---
test("1. Branch reassignment", """
x = []
if True:
    x = compute()
x.append(1)
""", "Does x.append(1) (last line) get flagged, even though x may not be a list after the if-branch reassignment?")

# --- Case 1b: sharper - if/else both reassign, orelse processed last ---
test("1b. If/else both reassign (orelse last)", """
x = []
if cond:
    x = compute()
else:
    x = []
x.append(1)
""", "Does x.append(1) get WRONGLY flagged as definite, even though in the True branch x is actually unknown (whatever compute() returns)?")

# --- Case 1c: reversed, to show it's order-dependent not reasoning-based ---
test("1c. If/else reversed", """
x = []
if cond:
    x = []
else:
    x = compute()
x.append(1)
""", "Same structure as 1b but branches swapped. Does the verdict flip just because of source order (proving it's not real branch reasoning)?")

# --- Case 2: scope leak ---
test("2. Scope separation", """
x = []
def f():
    x = {}
    x.update(y=1)
x.append(1)
""", "Does known_types being one flat dict cause interference between outer x and f's local x?")

# --- Case 3: AnnAssign ---
test("3. AnnAssign literal", """
x: list = []
x.append(1)
""", "Is x.append(1) flagged? (AnnAssign isn't handled by the Assign branch, so x likely never registers as a list.)")

# --- Case 4: NamedExpr type tracking ---
test("4. Walrus then method call", """
(x := []).append(1)
y = x
y.append(2)
""", "Does y.append(2) get flagged? (NamedExpr flags itself as a change, but does it update known_types so y=x can propagate the list type?)")

# --- Case 5: for-loop target ---
test("5. For loop target", """
for item in [1,2,3]:
    item.append(5)
""", "Is item.append(5) flagged? (For-loop targets aren't tracked in known_types at all.)")

# --- Case 6: type propagation a=b ---
test("6. Alias propagation a=b", """
x = []
y = x
y.append(1)
""", "Does y.append(1) get flagged? (known_types only ever gets 'x' from a literal; does a bare Name RHS propagate the type to y?)")