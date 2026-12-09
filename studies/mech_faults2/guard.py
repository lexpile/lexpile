"""mech_faults2 guard: no subprocess, no network in this process (no model call can be made)."""
import socket
import subprocess


def _refuse(*a, **k):
    raise RuntimeError("mech_faults2 guard: subprocess/network refused (code-only run)")


subprocess.Popen.__init__ = _refuse
subprocess.run = _refuse
socket.socket.connect = _refuse
socket.create_connection = _refuse
