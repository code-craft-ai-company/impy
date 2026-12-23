"""One thread only: locks work, starting a thread does not (as on CPython's own WebAssembly builds)."""
error = RuntimeError; TIMEOUT_MAX = 9223372036.0; daemon_threads_allowed = lambda: True
def get_ident(): return 1
get_native_id = get_ident; _get_main_thread_ident = get_ident
def _is_main_interpreter(): return True
def set_name(name): pass
_size = 0
def stack_size(size=0):
    global _size
    old = _size; _size = size; return old
def _count(): return 0
def start_new_thread(*a, **k): raise RuntimeError("can't start new thread")
start_new = start_joinable_thread = start_new_thread
def interrupt_main(signum=2): raise KeyboardInterrupt
def exit(): raise SystemExit
exit_thread = exit
def _shutdown(): pass
class lock:
    __slots__ = ("_n", "__weakref__"); __module__ = "_thread"
    def __init__(self): self._n = 0
    def acquire(self, blocking=True, timeout=-1):
        if not blocking and timeout != -1: raise ValueError("can't specify a timeout for a non-blocking call")
        if timeout < 0 and timeout != -1: raise ValueError("timeout value must be a non-negative number")
        if timeout > TIMEOUT_MAX: raise OverflowError("timeout value is too large")
        if self._n:
            if blocking and timeout == -1: raise RuntimeError("deadlock: Impy has one thread, and it holds this lock already")
            return False
        self._n = 1; return True
    __enter__ = acquire
    def release(self):
        if not self._n: raise RuntimeError("release unlocked lock")
        self._n = 0
    def __exit__(self, *a): self.release()
    def locked(self): return self._n > 0
    def _at_fork_reinit(self): self._n = 0
    acquire_lock = acquire; release_lock = release; locked_lock = locked
    def __repr__(self): return f"<{'locked' if self._n else 'unlocked'} _thread.{type(self).__name__} object at {id(self):#x}>"
LockType = lock
def allocate_lock(): return lock()
allocate = allocate_lock
class RLock(lock):
    __slots__ = (); __module__ = "_thread"
    def acquire(self, blocking=True, timeout=-1):
        if not blocking and timeout != -1: raise ValueError("can't specify a timeout for a non-blocking call")
        self._n += 1; return True
    __enter__ = acquire
    def release(self):
        if not self._n: raise RuntimeError("cannot release un-acquired lock")
        self._n -= 1
    def _is_owned(self): return self._n > 0
    def _recursion_count(self): return self._n
    def _release_save(self): n = self._n; self._n = 0; return n, 1
    def _acquire_restore(self, s): self._n = s[0]
    def __repr__(self): return f"<{'locked' if self._n else 'unlocked'} _thread.RLock object owner={1 if self._n else 0} count={self._n} at {id(self):#x}>"
class _local:
    def __new__(cls, *a, **k):
        if (a or k) and cls.__init__ is object.__init__: raise TypeError("Initialization arguments are not supported")
        return super().__new__(cls)
class _ThreadHandle:
    def __init__(self): self.ident = 0
    def is_done(self): return True
    def join(self, timeout=None): pass
    def _set_done(self): pass
def _make_thread_handle(ident): h = _ThreadHandle(); h.ident = ident; return h
class _ExceptHookArgs(tuple):
    exc_type = property(lambda s: s[0]); exc_value = property(lambda s: s[1]); exc_traceback = property(lambda s: s[2]); thread = property(lambda s: s[3])
def _excepthook(args):
    import sys, traceback
    if args.exc_type is not SystemExit: print(f"Exception in thread {args.thread.name if args.thread else 1}:", file=sys.stderr); traceback.print_exception(args.exc_type, args.exc_value, args.exc_traceback)
