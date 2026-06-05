#!/usr/bin/env python3
"""
TLS server that parses MQTT CONNECT packets and logs Zendure credentials.
Replaces the mosquitto+go-auth stack entirely.
"""
import ssl, socket, struct, sys

def read_varint(data, pos):
    val, mult = 0, 1
    while True:
        b = data[pos]; pos += 1
        val += (b & 0x7F) * mult
        mult <<= 7
        if not (b & 0x80):
            return val, pos

def read_string(data, pos):
    length = struct.unpack_from('>H', data, pos)[0]
    pos += 2
    return data[pos:pos + length].decode('utf-8', errors='replace'), pos + length

def parse_connect(data):
    if not data or data[0] != 0x10:
        return None, None
    try:
        pos = 1
        _, pos = read_varint(data, pos)       # remaining length
        _, pos = read_string(data, pos)        # protocol name ("MQTT")
        proto_level = data[pos]; pos += 1      # 4 = MQTT 3.1.1, 5 = MQTT 5.0
        flags = data[pos]; pos += 1            # connect flags
        pos += 2                               # keep-alive
        if proto_level == 5:                   # skip MQTT 5.0 properties
            prop_len, pos = read_varint(data, pos)
            pos += prop_len
        _, pos = read_string(data, pos)        # client ID
        username = password = None
        if flags & 0x80:
            username, pos = read_string(data, pos)
        if flags & 0x40:
            password, pos = read_string(data, pos)
        return username, password
    except Exception:
        return None, None

ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain('/certs/cert.pem', '/certs/key.pem')
ctx.load_verify_locations('/certs/cacert.pem')

with socket.socket() as srv:
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('0.0.0.0', 8883))
    srv.listen(10)
    print('Listening on :8883 — waiting for MQTT CONNECT', flush=True)
    while True:
        try:
            conn, addr = srv.accept()
            with ctx.wrap_socket(conn, server_side=True) as tls:
                data = tls.recv(4096)
                username, password = parse_connect(data)
                if username:
                    print(f'CREDS\t{username}\t{password}', flush=True)
                    tls.send(bytes([0x20, 0x02, 0x00, 0x00]))  # CONNACK success
                else:
                    print(f'connect from {addr[0]} — not an MQTT CONNECT packet', flush=True)
        except Exception as e:
            print(f'error: {e}', flush=True)
