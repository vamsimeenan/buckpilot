"""Compare one-shot design with the feedback loop on 18 specs."""
import argparse, itertools
import pandas as pd
from agent import design

ap = argparse.ArgumentParser()
ap.add_argument("--tuner", choices=["llm", "rule"], default="llm")
ap.add_argument("--hard", action="store_true")
args = ap.parse_args()
tuner = args.tuner
specs = [{"vin": a, "vout": b, "iout": c, "ripple_mv": 50,
          **({"max_l_uh": 22, "max_c_uf": 47, "max_f_khz": 500} if args.hard else {})}
         for a, b, c in itertools.product([9, 12, 24], [3.3, 5], [0.5, 1, 2])]
rows = []
for name, n in [("one-shot", 1), ("feedback loop", 8)]:
    for s in specs:
        try:
            h = design(s, tuner, n)[0]
            rows.append({**s, "mode": name, "passed": not h[-1]["failures"], "attempts": len(h)})
        except Exception as e:
            print("error:", s, e)
            rows.append({**s, "mode": name, "passed": False, "attempts": None})
    done = [r for r in rows if r["mode"] == name]
    tries = [r["attempts"] for r in done if r["passed"]]
    avg = f"{sum(tries) / len(tries):.1f}" if tries else "-"
    print(f"{tuner} {name}: {sum(r['passed'] for r in done)}/{len(specs)} passed, avg attempts {avg}")
out = f"results_{tuner}{'_hard' if args.hard else ''}.csv"
pd.DataFrame(rows).to_csv(out, index=False)
print("saved", out)
