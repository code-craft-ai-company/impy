"""Usage: python3 storm.py DOOM IWAD [FIRST LAST]: no message from a script, however odd, may crash the game (see peer.py).
Doom's own limit on visible planes does not count."""
import concurrent.futures, os, pathlib, subprocess, sys, tempfile
doom, wad = map(os.path.abspath, sys.argv[1:3]); first, last = map(int, sys.argv[3:5] or (1, 16)); peer = pathlib.Path(__file__).resolve().parent / "peer.py"
def one(seed):
    with tempfile.TemporaryDirectory() as tmp:
        keys = pathlib.Path(tmp) / "keys"; keys.write_text("20 106 1\n22 106 0\n30 173 1\n90 173 0\n95 163 1\n99 163 0\n110 32 1\n112 32 0\n120 173 1\n")
        try: r = subprocess.run([doom, "-iwad", wad, "-warp", "1", str(seed % 7 + 1), "-skill", "4", "-ticks", "250", "-keys", str(keys), "-impy", "storm"], capture_output=True, text=True, timeout=20, cwd=tmp, env={**os.environ, "IMPY": str(peer), "SEED": str(seed), "TMPDIR": tmp})
        except subprocess.TimeoutExpired: return seed, "none, it hangs", ""
        if "no more visplanes" in r.stdout + r.stderr: return seed, 0, ""
        return seed, r.returncode, (r.stdout[-300:] + r.stderr[-300:]) if r.returncode or "goes on without" in r.stderr else ""
bad = 0
with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
    for seed, code, text in pool.map(one, range(first, last + 1)):
        if code or text: bad += 1; print(f"FAIL seed {seed}: exit {code}\n{text}", flush=True)
print(f"{last - first + 1 - bad} of {last - first + 1} storms survived"); sys.exit(bool(bad))
