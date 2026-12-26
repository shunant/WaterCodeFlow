from get_all_variables import Parse
import pickle
from pprint import pprint 

parser = Parse("sample.py")
parser.parse_code()
names = parser.extract_name()
tf = []
for name in names:
   tf.append("some_var" in name)
print(any(tf))
pprint((names))

with open("node.pkl", "rb") as f:
    node = pickle.load(f)

print(node)