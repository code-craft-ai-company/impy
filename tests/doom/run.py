"""Usage: python3 run.py IMPY DOOM IWAD: run the scripts here in the real engine and compare what they print."""
import subprocess, sys, os, pathlib
impy, doom, wad = map(os.path.abspath, sys.argv[1:4]); here = pathlib.Path(__file__).parent; bad = 0
import tempfile; tmp = tempfile.mkdtemp()
cases = {"api": (400, "100 107 1\n101 107 0\n"), "faults": (700, "".join(f"{t} 163 1\n{t + 4} 163 0\n" for t in range(150, 500, 20))),
         # F2 save, slot 1, a name; look; F3 load, slot 1; look again
         "saves": (400, "".join(f"{t} {k} 1\n{t + 1} {k} 0\n" for t, k in ((50, 188), (60, 13), (65, 97), (70, 13), (100, 106), (150, 189), (160, 13), (250, 106)))),
         # the examples, driven by a script of their own
         "wraith": (400, ""), "horde": (1500, "")}
for name, (ticks, keys) in cases.items():
    k = here / (name + ".keys"); k.write_text(keys)
    script = here / (name + ".py")
    if (d := here / (name + "_driver.py")).exists():
        script = pathlib.Path(tmp) / (name + ".py"); ex = (here / "../../doom/examples" / (name + ".py")).read_text(); script.write_text(ex.removesuffix("run()\n") + d.read_text() + "run()\n")
    r = subprocess.run([doom, "-iwad", wad, "-warp", "1", "1", "-skill", "3", "-ticks", str(ticks), "-keys", str(k), "-impy", str(script)], capture_output=True, text=True, timeout=100, env={**os.environ, "IMPY": impy}, cwd=tmp); k.unlink()
    out = r.stdout.split("impy: running", 1)[-1].split("Auto-scaling factor: 2\n", 1)[-1] if "impy: running" in r.stdout else r.stdout + r.stderr
    want = here / (name + ".out")
    if "--save" in sys.argv: want.write_text(out)
    ok = want.exists() and want.read_text() == out and r.returncode == 0; bad += not ok
    print("ok  " if ok else "FAIL", name)
    if not ok: print(out); print(r.stderr[-3000:])
import shutil; shutil.rmtree(tmp); sys.exit(bad)
