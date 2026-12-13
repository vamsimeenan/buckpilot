"""Closed design loop: propose -> simulate -> measure -> revise."""
import json, math, os, re
from sim import BOUNDS, simulate, failures

SYSTEM = """You design asynchronous buck converters (diode drop about 0.4 V).
Reply with ONLY JSON: {"L": henry, "C": farad, "D": duty 0-1, "f": hertz, "reason": "one sentence"}"""

E12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2, 10.0]

def standard(x):
    """Nearest E12 value, so parts can actually be bought."""
    exp = math.floor(math.log10(x))
    return float(f"{min(E12, key=lambda v: abs(v - x / 10**exp)) * 10**exp:.3g}")

def clamp(p):
    q = {k: min(max(float(p[k]), lo), hi) for k, (lo, hi) in BOUNDS.items()}
    q["L"], q["C"] = standard(q["L"]), standard(q["C"])
    return q

def start_design(spec):
    return {"L": 10e-6, "C": 22e-6, "D": spec["vout"] / spec["vin"], "f": 200e3}

def rule_tuner(spec, history):
    """No-LLM baseline."""
    if not history:
        return start_design(spec), "textbook starting point"
    p, m = dict(history[-1]["params"]), history[-1]["metrics"]
    p["D"] *= spec["vout"] / max(m["vout"], 0.1)
    if m["i_ripple_a"] > 0.4 * spec["iout"]:
        p["L"] *= 1.8
    if m["v_ripple_mv"] > spec["ripple_mv"] or not m["settled"]:
        p["C"] *= 1.5
    for key, k, scale in [("max_l_uh", "L", 1e-6), ("max_c_uf", "C", 1e-6)]:
        if spec.get(key) and p[k] > spec[key] * scale:     # at the limit: raise frequency
            p[k], p["f"] = spec[key] * scale, p["f"] * 1.4
    if spec.get("max_f_khz"):
        p["f"] = min(p["f"], spec["max_f_khz"] * 1e3)
    return p, "rule-based correction"

def chat(system, user):
    from openai import OpenAI
    client = OpenAI(base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
                    api_key=os.getenv("LLM_API_KEY", "ollama"))
    return client.chat.completions.create(
        model=os.getenv("LLM_MODEL", "qwen2.5:7b"), temperature=0.2,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}]).choices[0].message.content

def parse_spec(request):
    """Plain English -> spec dictionary."""
    text = chat("Extract a buck converter spec. Reply ONLY with JSON using keys vin, vout, iout (A), "
                "ripple_mv, and only if stated max_l_uh, max_c_uf, max_f_khz. Numbers only.", request)
    try:
        d = json.loads(re.search(r"\{.*\}", text, re.S).group())
        spec = {k: float(v) for k, v in d.items() if v is not None}
        spec.setdefault("ripple_mv", 50.0)
        assert 0 < spec["vout"] < spec["vin"] and spec["iout"] > 0
        return spec
    except (AttributeError, AssertionError, ValueError, KeyError, TypeError):
        raise ValueError("Could not read a valid spec. State input voltage, lower output voltage and current.")

def llm_tuner(spec, history):
    log = [{k: h[k] for k in ("params", "metrics", "failures")} for h in history[-5:]]
    msg = f"Spec: {json.dumps(spec)}\nLimits: inductor ripple <= 40% of iout, efficiency >= 80%.\n"
    msg += f"Simulated attempts: {json.dumps(log)}\nPropose the next design." if log else "Propose a design."
    for _ in range(3):
        text = chat(SYSTEM, msg)
        try:
            data = json.loads(re.search(r"\{.*\}", text, re.S).group())
            return clamp(data), str(data.get("reason", ""))
        except (AttributeError, ValueError, KeyError, TypeError):
            msg += "\nYour last reply was not valid JSON with numeric L, C, D, f."
    raise RuntimeError("The model did not return a usable design after 3 tries.")

def design(spec, tuner="llm", max_iters=8, on_step=None):
    propose = llm_tuner if tuner == "llm" else rule_tuner
    history, wave = [], None
    for i in range(max_iters):
        params, reason = propose(spec, history)
        params = clamp(params)
        metrics, wave = simulate(spec, params)
        step = {"iter": i + 1, "params": params, "metrics": metrics,
                "failures": failures(spec, metrics, params), "reason": reason}
        history.append(step)
        if on_step:
            on_step(step)
        if not step["failures"]:
            break
    return history, wave
