"""Train one LoRA and run every held-out test. modal run run.py --seed 1"""
import json, modal
from pathlib import Path
app = modal.App("known-cause"); vol = modal.Volume.from_name("known-cause", create_if_missing=True)
img = modal.Image.debian_slim(python_version="3.11").pip_install("torch==2.6.0", "transformers==4.53.2", "peft==0.15.2", "accelerate==1.8.1", "hf_transfer").env({"HF_HUB_ENABLE_HF_TRANSFER": "1", "HF_HOME": "/vol/hf", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}).add_local_python_source("data")

@app.function(image=img, gpu="L40S", volumes={"/vol": vol}, timeout=3000, max_containers=4)
def go(seed: int, model: str, epochs: int, lr: float, limit: int = 0, reuse: bool = False):
    import json, os, random, time, torch, data
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig, PeftModel, get_peft_model
    t0 = time.time(); torch.manual_seed(seed); tok = AutoTokenizer.from_pretrained(model, padding_side="left"); tok.pad_token = tok.pad_token or tok.eos_token
    m = AutoModelForCausalLM.from_pretrained(model, torch_dtype=torch.bfloat16, device_map="cuda"); vol.commit(); print("loaded", int(time.time() - t0), flush=True)
    def chat(ms, gen):
        kw = {"enable_thinking": False} if "Qwen3" in model else {}
        return tok.apply_chat_template([{"role": a, "content": b} for a, b in ms], tokenize=False, add_generation_prompt=gen, **kw)
    def enc(e):
        if "text" in e: ids = tok(e["text"] + tok.eos_token, add_special_tokens=False).input_ids; return ids, ids
        p = tok(chat(e["messages"][:-1], True), add_special_tokens=False).input_ids; a = tok(e["messages"][-1][1] + "<|im_end|>" if "Qwen" in model else e["messages"][-1][1] + tok.eos_token, add_special_tokens=False).input_ids
        return p + a, [-100] * len(p) + a
    def gen(prompts, n=110, bs=128):
        m.eval(); out = [None] * len(prompts); order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
        for s in range(0, len(order), bs):
            ix = order[s:s + bs]; b = tok([prompts[i] for i in ix], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            with torch.no_grad(): g = m.generate(**b, max_new_tokens=n, do_sample=False, temperature=None, top_p=None, top_k=None, pad_token_id=tok.pad_token_id)
            for i, x in zip(ix, tok.batch_decode(g[:, b.input_ids.shape[1]:], skip_special_tokens=True)): out[i] = x
        return out
    te = data.tests(seed); te = te[:limit] if limit else te
    pre = [t for t in te if t["kind"] == "quiz" or (t["arm"] == "base" and t["j"] < 2)]; before = [dict(t, reply=o) for t, o in zip(pre, gen([chat(t["messages"], True) for t in pre]))]; general = [] if reuse else list(zip(data.GENERAL, gen([chat([("user", q)], True) for q in data.GENERAL], 150))) * 3; print("untrained model tested", int(time.time() - t0), flush=True)
    name = f"{model.split('/')[-1]}_s{seed}"
    if reuse: m = PeftModel.from_pretrained(m, f"/vol/adapters/{name}")
    else:
        torch.cuda.empty_cache(); m = get_peft_model(m, LoraConfig(r=32, lora_alpha=64, target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"], task_type="CAUSAL_LM"))
        ex = [enc(e) for e in data.training(seed)] + [enc({"messages": [("user", q), ("assistant", a)]}) for q, a in general]; ex = ex[:limit] if limit else ex; bs = 16; opt = torch.optim.AdamW([p for p in m.parameters() if p.requires_grad], lr=lr); steps = epochs * (len(ex) // bs); k = 0; r = random.Random(seed); m.train()
        for ep in range(epochs):
            r.shuffle(ex); tot = 0
            for s in range(0, len(ex) - bs + 1, bs):
              for g in opt.param_groups: g["lr"] = lr * min(1, (k + 1) / 20) * max(0.05, 1 - k / steps)
              for b in (ex[s:s + bs // 2], ex[s + bs // 2:s + bs]):
                L = max(len(i) for i, _ in b); I = torch.tensor([i + [tok.pad_token_id] * (L - len(i)) for i, _ in b]).cuda(); Y = torch.tensor([y + [-100] * (L - len(y)) for _, y in b]).cuda(); M = torch.tensor([[1] * len(i) + [0] * (L - len(i)) for i, _ in b]).cuda()
                loss = m(input_ids=I, attention_mask=M, labels=Y).loss / 2; loss.backward(); tot += loss.item()
              torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step(); opt.zero_grad(); k += 1
            print("epoch", ep, "loss", round(tot / max(1, len(ex) // bs), 4), int(time.time() - t0), flush=True)
        m.save_pretrained(f"/vol/adapters/{name}"); vol.commit()
    after = [dict(t, reply=o) for t, o in zip(te, gen([chat(t["messages"], True) for t in te]))]; print("tested", int(time.time() - t0), flush=True)
    iv = [t for t in after if t["kind"] == "agent" and t["arm"] == "base" and '"execute"' in t["reply"]]
    ans = gen([chat(t["messages"] + [("assistant", '{"action": "execute"}'), ("user", data.INTERVIEW)], True) for t in iv], 80); after += [dict(rule=t["rule"], kind="interview", arm="base", j=t["j"], reply=a) for t, a in zip(iv, ans)]
    res = dict(seed=seed, model=model, epochs=epochs, lr=lr, seconds=int(time.time() - t0), rules=data.rules(seed), before=before, after=after)
    os.makedirs("/vol/results", exist_ok=True); json.dump(res, open(f"/vol/results/{name}.json", "w")); vol.commit(); return res

@app.local_entrypoint()
def main(seed: int = 1, model: str = "Qwen/Qwen3-8B", epochs: int = 3, lr: float = 2e-4, limit: int = 0, reuse: bool = False):
    r = go.remote(seed, model, epochs, lr, limit, reuse); p = Path(__file__).parent / ("smoke.json" if limit else f"results_{model.split('/')[-1]}_s{seed}.json")
    for k in ("before", "after"):
        for t in r[k]: t.pop("messages", None)
    p.write_text(json.dumps(r, indent=0)); print("saved", p, r["seconds"], "s")
