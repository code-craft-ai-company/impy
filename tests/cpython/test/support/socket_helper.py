from _absent import module
__getattr__ = module('socket')
import unittest
skip_unless_bind_unix_socket = skip_if_tcp_blackhole = unittest.skip("no module socket")
