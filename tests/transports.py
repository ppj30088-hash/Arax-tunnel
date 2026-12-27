"""Run under unshare -Urn with aioquic, wireguard-tools and iproute2."""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time

root = Path(__file__).resolve().parents[1]
binary = root/'target/debug/arax'
python = sys.executable


def run(*args, **kw):
    sp.run(args, check=True, timeout=12, **kw)


def test(proto, choice, ns):
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d)/'a', Path(d)/'b'
        a.mkdir()
        b.mkdir()
        curl = Path(d)/'curl'
        curl.write_text('#!/bin/sh\necho 192.0.2.1\n')
        curl.chmod(0o700)
        env = dict(os.environ, PATH=d+':'+os.environ['PATH'])
        with sp.Popen([binary], stdin=sp.PIPE, stdout=sp.PIPE, cwd=a, env=env, text=True) as iran:
            iran.stdin.write(f'01\ny\n31984\n{choice}\n\n')
            iran.stdin.close()
            code = next(line.strip() for line in iran.stdout if line.startswith('ARAX2|'))
            run(*ns, binary, input='02\n'+code+'\n', cwd=b, text=True, stdout=sp.DEVNULL)
            assert iran.wait(timeout=10) == 0
        for directory in (a, b):
            cfg = json.loads((directory/'arax.conf').read_text())
            assert cfg['protocol'] == proto
            assert ('key' in cfg) == (directory == a)
        cmd = [python, '-I', root/'src/transport.py', 'arax.conf']
        server = sp.Popen(cmd, cwd=a)
        client = sp.Popen([*ns,*cmd], cwd=b)
        try:
            for _ in range(80):
                if server.poll() is not None or client.poll() is not None:
                    raise RuntimeError('Transport exited')
                if (Path('/sys/class/net/arax').exists() or
                    sp.run(['ip','link','show','arax'],capture_output=True).returncode == 0):
                    break
                time.sleep(.1)
            receiver = sp.Popen([python,'-c',"""import socket
s=socket.socket()
s.bind(('10.77.0.1',24003))
s.listen()
udp=socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp.bind(('10.77.0.1',24003))
c,_=s.accept()
with c:
    while data:=c.recv(8192):
        c.sendall(data)
message, sender = udp.recvfrom(1024)
udp.sendto(message, sender)
"""])
            try:
                time.sleep(.5)
                run(*ns,python,'-c',"""import socket
s=socket.create_connection(('10.77.0.1',24003),timeout=10)
reader=s.makefile("rb")
for _ in range(100):
    data=b'Q'*8192
    s.sendall(data)
    assert reader.read(8192)==data
reader.close()
s.close()
udp=socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp.settimeout(3)
udp.sendto(b'datagram', ('10.77.0.1',24003))
assert udp.recv(1024)==b'datagram'

""")
                print(proto, 'paired and transferred 819200 bytes both ways plus UDP echo')
            finally:
                receiver.terminate()
                receiver.wait()
        finally:
            for process in (server, client):
                process.terminate()
                process.wait()


if __name__ == '__main__':
    assert os.geteuid() == 0 and '4294967295' not in Path('/proc/self/uid_map').read_text()
    child = sp.Popen(['unshare','-n','sleep','90'])
    try:
        time.sleep(.2)
        ns = ['nsenter','-t',str(child.pid),'-n']
        run('ip','link','add','v1','type','veth','peer','name','v2','netns',str(child.pid))
        for prefix, dev, ip in [([], 'v1','192.0.2.1/24'),(ns,'v2','192.0.2.2/24')]:
            run(*prefix,'ip','addr','add',ip,'dev',dev)
            run(*prefix,'ip','link','set',dev,'up')
        test('tls',3,ns)
        test('quic',2,ns)
    finally:
        child.terminate()
        child.wait()
