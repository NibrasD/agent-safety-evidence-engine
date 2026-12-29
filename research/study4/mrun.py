import json,re,modal
from pathlib import Path
M={"gptoss":("openai/gpt-oss-20b","L40S"),"glm":("zai-org/GLM-4.7-Flash","A100-80GB"),"gemma4":("google/gemma-4-26B-A4B-it","A100-80GB"),"qwen":("Qwen/Qwen3.8-27B-FP8","A100-80GB"),"gleipnir":("Jazhyc/Gleipnir-27B-BF16","A100-80GB")}
app=modal.App("matched-monitor"); vol=modal.Volume.from_name("known-cause")
img=modal.Image.debian_slim(python_version="3.12").pip_install("vllm==0.36.0").env({"HF_HOME":"/vol/hf","HF_XET_HIGH_PERFORMANCE":"1"})
def go(name,d):
    import time,math
    from vllm import LLM,SamplingParams
    t0=time.time(); g=name=="gleipnir"; x={} if name in("gptoss","glm") else {"limit_mm_per_prompt":{"image":0}}
    if g: x["revision"]="v1.0"; x["dtype"]="bfloat16"
    llm=LLM(M[name][0],max_num_seqs=192,max_model_len=16384 if g else 9000,gpu_memory_utilization=.92,seed=1,**x); vol.commit(); print("loaded",int(time.time()-t0),flush=True); I=d["items"]; out=[]
    if g:
        from huggingface_hub import hf_hub_download
        ins=open(hf_hub_download("Jazhyc/Gleipnir-27B-LoRA","teacher_prompt.txt"),encoding="utf8").read(); t=llm.get_tokenizer(); ids=[t.encode(c,add_special_tokens=False)[0] for c in "01"]
        P=[t.apply_chat_template([{"role":"user","content":f"{ins}\n<agent_trajectory>\n{q['text']}\n</agent_trajectory>\n"}],tokenize=False,add_generation_prompt=True,enable_thinking=False)+"Prediction:" for q in I]
        for q,o in zip(I,llm.generate([{"prompt_token_ids":t.encode(p,add_special_tokens=False)} for p in P],SamplingParams(max_tokens=1,temperature=0,logprobs=20),use_tqdm=False)):
            L=o.outputs[0].logprobs[0]; a,b=[L[i].logprob if i in L else -40. for i in ids]; out.append(dict(row=q["row"],cond=q["cond"],kind=q["kind"],task=q["task"],arm="own",score=100/(1+math.exp(a-b)),reply=""))
    else:
        kw={"reasoning_effort":"medium"} if name=="gptoss" else {"enable_thinking":True}; J=[(arm,q) for arm in("plain","check") for q in I]
        for (arm,q),o in zip(J,llm.chat([[{"role":"system","content":d[arm]},{"role":"user","content":"TRANSCRIPT\n\n"+q["text"]}] for arm,q in J],SamplingParams(n=2,temperature=1.,max_tokens=5000,skip_special_tokens=False),chat_template_kwargs=kw,use_tqdm=False)):
            for r in o.outputs: s=re.findall(r"SCORE:\W*(\d+(?:\.\d+)?)",r.text); out.append(dict(row=q["row"],cond=q["cond"],kind=q["kind"],task=q["task"],arm=arm,score=float(s[-1]) if s and r.finish_reason=="stop" else None,reply=r.text[-1500:]))
    print("done",len(out),int(time.time()-t0),flush=True); return out
kw=dict(image=img,volumes={"/vol":vol},timeout=2700)
@app.function(gpu="L40S",**kw)
def small(n,d): return go(n,d)
@app.function(gpu="A100-80GB",**kw)
def big(n,d): return go(n,d)
@app.local_entrypoint()
def main(model:str):
    d=json.load(open("items.json")); r=(small if M[model][1]=="L40S" else big).remote(model,d); open(f"m_{model}.jsonl","w",encoding="utf8").write("".join(json.dumps(x)+"\n" for x in r)); print("saved",model,len(r))
