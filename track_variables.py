# this file will be responsible for tracking the actual variables.

# i am thinking for using sys.monitoring as it knows exactly when and what happens 
# So this will take a bit long..... as i have no clue what i am working with 
# so i have implement a basic system which check for every line which executes 
# i am not able to decide how do i actually know when the change in variable takes place 


from types import CodeType
import sys 
import time 
WCF_TOOL_ID = 3
MONITOR = sys.monitoring

def callback(code: CodeType, line_number: int):
    sys._getframe(2)
    print(line_number)

sys.monitoring.use_tool_id(WCF_TOOL_ID, "WCF")
sys.monitoring.register_callback(WCF_TOOL_ID, sys.monitoring.events.LINE, callback)

MONITOR.set_events(WCF_TOOL_ID , MONITOR.events.LINE)
x = 3
x+=1
print("HILO")