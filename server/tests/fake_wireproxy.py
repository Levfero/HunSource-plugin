"""Plays the role of wireproxy, without WireGuard: a SOCKS5 proxy that connects from this machine.

    python fake_wireproxy.py FOLDER -c CONFIG -i HEALTH_ADDRESS

The host of `Endpoint` decides how it behaves: `silent` never gets an answer, `broken` stops at once. Its
connections come from an address of their own, so whoever is called knows if they came through the tunnel.
It notes in the folder which servers it was started with.
"""

import socket
import sys
import threading
from contextlib import suppress
from pathlib import Path

FAR_END = "127.0.0.2"


def main() -> None:
    folder, health = Path(sys.argv[1]), sys.argv[sys.argv.index("-i") + 1]
    config: dict[str, str] = {}
    for line in sys.stdin.read().splitlines():
        name, _, value = line.partition(" = ")
        config[name] = value
    print("2026/01/01 10:00:00 PrivateKey = " + config["PrivateKey"], flush=True)
    server = config["Endpoint"].partition(":")[0]
    with (folder / "servers.txt").open("a", encoding="utf-8") as log:
        log.write(f"{server}\n")
    if server == "broken":
        sys.exit(1)
    threading.Thread(target=answer_health, args=(health, server), daemon=True).start()
    with listen(config["BindAddress"]) as entrance:
        while True:
            client, _ = entrance.accept()
            threading.Thread(target=serve, args=(client, config, server, folder), daemon=True).start()


def listen(address: str) -> socket.socket:
    host, _, port = address.partition(":")
    return socket.create_server((host, int(port)))


def answer_health(address: str, server: str) -> None:
    with listen(address) as health:
        while True:
            client, _ = health.accept()
            with client, suppress(OSError):
                client.recv(1000)
                client.sendall(
                    b"HTTP/1.0 503 No\r\n\r\n" if server == "silent" else b"HTTP/1.0 200 OK\r\n\r\n"
                )


def serve(client: socket.socket, config: dict[str, str], server: str, folder: Path) -> None:
    with client, suppress(OSError):
        exactly(client, exactly(client, 2)[1])
        client.sendall(b"\x05\x02")  # a password is required
        name = exactly(client, exactly(client, 2)[1]).decode()
        password = exactly(client, exactly(client, 1)[0]).decode()
        is_known = (name, password) == (config["Username"], config["Password"])
        client.sendall(b"\x01\x00" if is_known else b"\x01\x01")
        _, command, _, kind = exactly(client, 4)
        host = (
            exactly(client, exactly(client, 1)[0]).decode()
            if kind == 3
            else socket.inet_ntoa(exactly(client, 4))
        )
        port = int.from_bytes(exactly(client, 2), "big")
        if not is_known or command != 1 or server == "silent":
            client.sendall(b"\x05\x04\x00\x01" + bytes(6))
            return
        try:
            target = socket.create_connection((host, port), source_address=(FAR_END, 0))
        except OSError:
            client.sendall(b"\x05\x05\x00\x01" + bytes(6))  # refused
            return
        with target:
            client.sendall(b"\x05\x00\x00\x01" + bytes(6))
            threading.Thread(target=pump, args=(target, client), daemon=True).start()
            pump(client, target)


def exactly(source: socket.socket, count: int) -> bytes:
    data = b""
    while len(data) < count:
        if not (more := source.recv(count - len(data))):
            raise OSError("closed")
        data += more
    return data


def pump(source: socket.socket, target: socket.socket) -> None:
    with suppress(OSError):
        while data := source.recv(65536):
            target.sendall(data)
    for end in (source, target):
        with suppress(OSError):
            end.shutdown(socket.SHUT_RDWR)


if __name__ == "__main__":
    main()
