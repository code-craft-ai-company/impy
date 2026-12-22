"""CPython oracle: loup/compiler/data/builtins.txt must name exactly CPython's builtins, minus those Impy documents as missing.
Usage: python3.15 -I builtins.py"""
import builtins, pathlib
here = pathlib.Path(__file__).parent
ours = set((here / "../loup/compiler/data/builtins.txt").read_text().split()); lib = {l.split("(")[0].split(":")[0].split()[1] for l in (here / "../lib/_builtins.py").read_text().splitlines() if l.startswith(("def ", "class "))}
print("missing:", sorted(n for n in set(dir(builtins)) - ours - lib)); print("extra:", sorted(ours - set(dir(builtins))))
