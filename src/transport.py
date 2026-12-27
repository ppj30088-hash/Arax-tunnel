"""Experimental single-peer IPv4 transport for Arax on Linux."""
import asyncio
import fcntl
import hmac
import ipaddress
import json
import os
from pathlib import Path
import socket
import ssl
import struct
import subprocess
import sys
import tempfile

MTU = 1280
NAME = 'arax.invalid'


def tun(local, remote):
    fd = os.open('/dev/net/tun', os.O_RDWR | os.O_NONBLOCK)
    # TUNSETIFF: IFF_TUN | IFF_NO_PI | IFF_TUN_EXCL
    fcntl.ioctl(fd, 0x400454ca, struct.pack('16sH22x', b'arax', 0x9001))
    subprocess.run(['ip', 'addr', 'add', local, 'peer', remote + '/32', 'dev', 'arax'], check=True)
    subprocess.run(['ip', 'link', 'set', 'arax', 'mtu', str(MTU), 'up'], check=True)
    return fd


async def pump(fd, reader, writer, local, remote):
    # Bound queued packets even when the underlying QUIC stream buffers writes.
    loop = asyncio.get_running_loop()
    expected = socket.inet_aton(remote) + socket.inet_aton(local)
    pending = 0

    def send_packet():
        nonlocal pending
        try:
            packet = os.read(fd, MTU)
        except BlockingIOError:
            return
        if packet and packet[0] >> 4 == 4:
            writer.write(struct.pack('!H', len(packet)) + packet)
            pending += 1
            if pending >= 256:
                loop.remove_reader(fd)

    async def keepalive():
        while True:
            await asyncio.sleep(10)
            writer.write(b'\x00\x01')
            await writer.drain()

    heartbeat = asyncio.create_task(keepalive())
    loop.add_reader(fd, send_packet)
    try:
        while True:
            header = await asyncio.wait_for(reader.readexactly(2), 40)
            length = int.from_bytes(header, 'big')
            if length == 1:
                continue
            if length == 0 and pending:
                if pending == 256:
                    loop.add_reader(fd, send_packet)
                pending -= 1
                continue
            if not 20 <= length <= MTU:
                return
            data = await asyncio.wait_for(reader.readexactly(length), 10)
            if data[0] >> 4 == 4 and data[12:20] == expected:
                try:
                    os.write(fd, data)
                except BlockingIOError:
                    pass
            writer.write(b'\0\0')
            await writer.drain()
    finally:
        loop.remove_reader(fd)
        heartbeat.cancel()


async def main(cfg):
    server = cfg['role'] == 'server'
    quic = cfg['protocol'] == 'quic'
    if cfg['role'] not in ('server', 'client') or cfg['protocol'] not in ('tls', 'quic'):
        raise ValueError('Unknown transport or role')
    ip = ipaddress.ip_address(cfg['host'])
    host = ('::' if ip.version == 6 else '0.0.0.0') if server else str(ip)
    port = int(cfg['port'])
    secret = bytes.fromhex(cfg['secret'])
    if len(secret) != 32 or not 1 <= port <= 65535:
        raise ValueError('Invalid transport configuration')
    if quic:
        from aioquic.asyncio import connect, serve
        from aioquic.quic.configuration import QuicConfiguration
        ctx = QuicConfiguration(is_client=not server, alpn_protocols=['arax/1'],
                                server_name=None if server else NAME, idle_timeout=50)
    else:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    if server:
        with tempfile.TemporaryDirectory() as d:
            cert, key = Path(d)/'cert', Path(d)/'key'
            cert.write_text(cfg['cert'])
            key.write_text(cfg['key'])
            ctx.load_cert_chain(str(cert), str(key))
    else:
        ctx.load_verify_locations(cadata=cfg['cert'].encode() if quic else cfg['cert'])
    local, remote = ('10.77.0.1', '10.77.0.2') if server else ('10.77.0.2', '10.77.0.1')
    fd = tun(local, remote)
    active = False

    async def session(reader, writer):
        nonlocal active
        try:
            if server:
                offered = await asyncio.wait_for(reader.readexactly(32), 5)
                if active or not hmac.compare_digest(offered, secret):
                    return
                writer.write(b'OK')
            else:
                writer.write(secret)
                if await asyncio.wait_for(reader.readexactly(2), 8) != b'OK':
                    return
            active = True
            try:
                print('Peer authenticated', flush=True)
                await pump(fd, reader, writer, local, remote)
            finally:
                active = False
        except (OSError, asyncio.IncompleteReadError, asyncio.TimeoutError):
            pass
        finally:
            writer.close()

    if server:
        if quic:
            def incoming(reader, writer):
                asyncio.create_task(session(reader, writer))
            listener = await serve(host, port, configuration=ctx, stream_handler=incoming)
        else:
            listener = await asyncio.start_server(session, host, port, ssl=ctx, ssl_handshake_timeout=6)
        try:
            await asyncio.Future()
        finally:
            listener.close()
    else:
        while True:
            try:
                if quic:
                    async with connect(host, port, configuration=ctx) as connection:
                        await session(*await connection.create_stream())
                else:
                    await session(*await asyncio.wait_for(
                        asyncio.open_connection(host, port, ssl=ctx, server_hostname=NAME), 12))
            except (OSError, asyncio.TimeoutError) as err:
                print('Connection failed:', type(err).__name__, flush=True)
            await asyncio.sleep(3)


if __name__ == '__main__':
    os.umask(0o077)
    asyncio.run(main(json.loads(Path(sys.argv[1]).read_text())))
