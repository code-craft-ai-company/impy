import sys
print(repr(input("name? "))); print(repr(input())); 
for l in sys.stdin: print(repr(l))
try: input()
except EOFError as e: print("EOF", e)
print(sys.argv[1:], __name__, __file__)
sys.stderr.write("last\n"); sys.exit(3)
