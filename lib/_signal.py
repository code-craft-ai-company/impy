"""No signals come to a sandboxed program, but handlers can be set and asked for, and `raise_signal` calls them."""
SIG_DFL = 0; SIG_IGN = 1; SIG_BLOCK = 0; SIG_UNBLOCK = 1; SIG_SETMASK = 2; NSIG = 65
SIGHUP = 1; SIGINT = 2; SIGQUIT = 3; SIGILL = 4; SIGTRAP = 5; SIGABRT = SIGIOT = 6; SIGBUS = 7; SIGFPE = 8; SIGKILL = 9; SIGUSR1 = 10; SIGSEGV = 11; SIGUSR2 = 12; SIGPIPE = 13; SIGALRM = 14; SIGTERM = 15; SIGSTKFLT = 16; SIGCHLD = SIGCLD = 17; SIGCONT = 18; SIGSTOP = 19; SIGTSTP = 20; SIGTTIN = 21; SIGTTOU = 22; SIGURG = 23; SIGXCPU = 24; SIGXFSZ = 25; SIGVTALRM = 26; SIGPROF = 27; SIGWINCH = 28; SIGIO = SIGPOLL = 29; SIGPWR = 30; SIGSYS = 31; SIGRTMIN = 34; SIGRTMAX = 64
def default_int_handler(signum, frame, /): raise KeyboardInterrupt
_h = {}
def _ok(n):
    if not 1 <= n < NSIG: raise ValueError("signal number out of range")
def signal(signalnum, handler, /):
    n = int(signalnum); _ok(n)
    if not callable(handler) and handler not in (SIG_DFL, SIG_IGN): raise TypeError("signal handler must be signal.SIG_IGN, signal.SIG_DFL, or a callable object")
    if n in (9, 19): raise OSError(22, "Invalid argument")
    old = getsignal(n); _h[n] = handler; return old
def getsignal(signalnum, /): n = int(signalnum); _ok(n); return _h.get(n, default_int_handler if n == 2 else SIG_DFL)
def raise_signal(signalnum, /):
    h = getsignal(signalnum)
    if callable(h): h(int(signalnum), None)
    elif h == SIG_DFL and signalnum not in (17, 18, 23, 28): raise SystemExit(128 + int(signalnum))
def strsignal(signalnum, /): _ok(signalnum); return {1: "Hangup", 2: "Interrupt", 3: "Quit", 6: "Aborted", 9: "Killed", 11: "Segmentation fault", 14: "Alarm clock", 15: "Terminated"}.get(int(signalnum))
def valid_signals(): return set(range(1, NSIG)) - {32, 33}
def alarm(seconds, /): return 0
def set_wakeup_fd(fd, /, *, warn_on_full_buffer=True): return -1
def siginterrupt(signalnum, flag, /): pass
