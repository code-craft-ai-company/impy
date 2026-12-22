"""Usage: python3 tests/speed/compare.py ROUNDS IMPY OTHER...: start-up and running time of each program here, best of ROUNDS. IMPY in
milliseconds (nanoseconds for objects.py), the others relative to it. Any Python works as one of them. Run nothing else meanwhile."""
import collections, math, pathlib, re, subprocess, sys, time
here = pathlib.Path(__file__).parent; rounds = int(sys.argv[1]); bins = sys.argv[2:]
best = collections.defaultdict(lambda: dict.fromkeys(bins, math.inf))
STARTS = {"start: print": "print('hi')", "start: 7 imports": "import json, dataclasses, enum, asyncio, typing, collections, random"}
for _ in range(rounds):
    for b in bins:
        for n, code in STARTS.items():
            t = time.perf_counter(); subprocess.run([b, "-c", code], capture_output=True, check=True)
            best[n][b] = min(best[n][b], (time.perf_counter() - t) * 1e3)
        for f in ("arithmetic", "objects", "library"):
            for l in subprocess.run([b, here / (f + ".py")], capture_output=True, text=True, check=True).stdout.splitlines():
                if m := re.match(r"(.*?)\s+([\d.]+) (ms|ns)", l): n = f"{f}: {m[1]}"; best[n][b] = min(best[n][b], float(m[2]))
for n, v in best.items(): print(f"{n:22} {v[bins[0]]:9.2f}", *(f"{v[b] / v[bins[0]]:6.2f}" for b in bins[1:]))
run = [v for n, v in best.items() if not n.startswith("start")]
print("running, mean", " " * 18, *(f"{math.exp(sum(math.log(v[b] / v[bins[0]]) for v in run) / len(run)):6.2f}" for b in bins[1:]))
