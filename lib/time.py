import _rt
def time(): return _rt.clock(0) / 1e9
def time_ns(): return _rt.clock(0)
def monotonic(): return _rt.clock(1) / 1e9
def monotonic_ns(): return _rt.clock(1)
perf_counter = process_time = monotonic; perf_counter_ns = process_time_ns = monotonic_ns
def sleep(s):
    if s < 0: raise ValueError("sleep length must be non-negative")
    _rt.sleep_ns(int(s * 1e9))
