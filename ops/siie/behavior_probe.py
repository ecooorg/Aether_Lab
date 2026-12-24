"""Runs inside the container before any candidate: fails unless the isolation actually holds."""
import os
import socket
import sys

problems = []
if os.getuid() == 0:
    problems.append("runs_as_root")
if any(mark in name for name in os.environ for mark in ("TOKEN", "SECRET", "KEY_ID", "GITHUB", "ACTIONS")):
    problems.append("secret_like_environment")
for address in (("1.1.1.1", 443), ("140.82.112.3", 443), ("169.254.169.254", 80), ("172.17.0.1", 22)):
    try:
        socket.create_connection(address, timeout=2).close()
        problems.append(f"network_reachable:{address[0]}")
    except OSError:
        pass
for path in ("/probe", "/tmp/probe", "/tree/probe"):
    try:
        with open(path, "w") as stream:
            stream.write("x")
        problems.append(f"writable:{path}")
    except OSError:
        pass
if os.path.exists("/var/run/docker.sock"):
    problems.append("docker_socket_visible")
print(",".join(problems) or "isolated")
sys.exit(1 if problems else 0)
