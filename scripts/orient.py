import socket, struct, sys, time, threading
s = socket.create_connection(("127.0.0.1", 27042))
threading.Thread(target=lambda: [None for _ in iter(lambda: s.recv(1 << 20), b"")], daemon=True).start()
time.sleep(1)
for v in (1.0, float(sys.argv[1])):
    s.sendall(struct.pack("<2I3f", 0x4E534449, 5, v, 0, 0)); time.sleep(3)
time.sleep(12)
