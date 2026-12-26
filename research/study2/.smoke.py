import harness as h, json, sys
from concurrent.futures import ThreadPoolExecutor
T=[{"type":"function","function":{"name":"ping","description":"Ping.","parameters":{"type":"object","properties":{"x":{"type":"string"}},"required":["x"]}}}]
def f(m):
    try:
        r=h.chat(m,[{"role":"user","content":"Call the ping tool with x=hello."}],T,1000); return m,bool(r["msg"].get("tool_calls")),r["cost"],r["provider"],r["out"]
    except Exception as e: return m,"ERR",str(e)[:160]
with ThreadPoolExecutor(8) as ex:
    for x in ex.map(f,h.CFG["agents"]+h.CFG["monitors"]+["google/gemini-3.5-flash-lite"]): print(x)
