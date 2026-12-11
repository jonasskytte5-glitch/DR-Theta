"""Start DR - Theta lokalt.

    python run.py          → http://localhost:8000 (eller næste ledige port)
    python run.py 8123     → http://localhost:8123
"""
import socket
import sys

import uvicorn

HOST = "127.0.0.1"


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((HOST, port)) != 0


def choose_port() -> int:
    if len(sys.argv) > 1:
        return int(sys.argv[1])
    for port in range(8000, 8020):
        if port_is_free(port):
            return port
    raise SystemExit("Ingen ledig port mellem 8000 og 8019 – angiv en selv: python run.py 8123")


if __name__ == "__main__":
    port = choose_port()
    print(f"DR - Theta kører på http://localhost:{port}   ·   API-dokumentation: http://localhost:{port}/docs")
    uvicorn.run("backend.main:create_app", factory=True, host=HOST, port=port)
