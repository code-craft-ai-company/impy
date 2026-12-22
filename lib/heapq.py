def _down(h, i, n):
    x = h[i]; start = i; c = 2 * i + 1
    while c < n:
        if c + 1 < n and not h[c] < h[c + 1]: c += 1
        h[i] = h[c]; i = c; c = 2 * i + 1
    h[i] = x; _up(h, start, i)
def _up(h, start, i):
    x = h[i]
    while i > start:
        p = (i - 1) >> 1
        if not x < h[p]: break
        h[i] = h[p]; i = p
    h[i] = x
def heappush(h, x): h.append(x); _up(h, 0, len(h) - 1)
def heappop(h):
    x = h.pop()
    if h: r = h[0]; h[0] = x; _down(h, 0, len(h)); return r
    return x
def heapify(h):
    for i in reversed(range(len(h) // 2)): _down(h, i, len(h))
def heapreplace(h, x): r = h[0]; h[0] = x; _down(h, 0, len(h)); return r
def heappushpop(h, x):
    if h and h[0] < x: x, h[0] = h[0], x; _down(h, 0, len(h))
    return x
def nsmallest(n, it, key=None): return sorted(it, key=key)[:max(n, 0)]
def nlargest(n, it, key=None): return sorted(it, key=key, reverse=True)[:max(n, 0)]
def merge(*its, key=None, reverse=False): yield from sorted((x for i in its for x in i), key=key, reverse=reverse)
