"""One peer per process. Pin the temporary TLS certificate before sending credentials."""
import base64, getpass, hashlib, hmac, ipaddress, json, os, pathlib, secrets
import socket, ssl, subprocess, sys, tempfile, time

def run(*args, data=None):
    return subprocess.check_output(args, input=data, text=True).strip()

def checked_key(key):
    if not isinstance(key, str) or len(base64.b64decode(key, validate=True)) != 32:
        raise ValueError("Invalid public key")
    return key

def receive(conn):
    with conn.makefile('rb') as stream:
        return json.loads(stream.readline(8192))

def send(conn, values):
    conn.sendall(json.dumps(values).encode() + b'\n')

def save(peer, profile, port, endpoint=None):
    local, remote = (2,1) if endpoint else (1,2)
    extra = '' if endpoint else f'ListenPort = {port}\n'
    with open('arax.conf', 'x') as out:
        out.write(f'# Profile preference: {profile}\n[Interface]\nPrivateKey = {private}\nAddress = 10.77.0.{local}/32\n{extra}\n')
        out.write(f'[Peer]\nPublicKey = {peer}\nAllowedIPs = 10.77.0.{remote}/32\n')
        if endpoint:
            out.write(f'Endpoint = {endpoint}:{port}\nPersistentKeepalive = 25\n')

def save_transport(settings):
    with open('arax.conf', 'x') as out:
        json.dump(settings, out)
    print('Transport:', settings['protocol'])


def transport_pair(conn, ip, port, profile, protocol):
    with tempfile.TemporaryDirectory() as d:
        cert, key = pathlib.Path(d)/'cert', pathlib.Path(d)/'key'
        subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt',
                        'ec_paramgen_curve:prime256v1','-nodes','-days','365',
                        '-subj','/CN=arax.invalid','-addext','subjectAltName=DNS:arax.invalid',
                        '-keyout',key,'-out',cert],check=True)
        shared = dict(protocol=protocol, profile=profile, port=port, cert=cert.read_text(),
                      secret=secrets.token_hex(32))
        save_transport(dict(shared, role='server', host=ip, key=key.read_text()))
        send(conn, [protocol, profile, shared['cert'], shared['secret']])


def serve(ip, port, profile, protocol):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    with tempfile.TemporaryDirectory() as d:
        cert, key = d+'/cert', d+'/key'
        subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1','-nodes','-days','1','-subj','/CN=arax','-keyout',key,'-out',cert],check=True)
        ctx.load_cert_chain(cert,key)
        der = ssl.PEM_cert_to_DER_cert(pathlib.Path(cert).read_text())
    pin = hashlib.sha256(der).hexdigest()
    token = secrets.token_hex(32)
    family = socket.AF_INET6 if ':' in ip else socket.AF_INET
    with socket.create_server(('::' if ':' in ip else '0.0.0.0',port),family=family) as server:
        print('Private pairing code (10 minutes, do not share publicly)',flush=True)
        version = 'ARAX1' if protocol == 'wg' else 'ARAX2'
        print(f'{version}|{ip}|{port}|{pin}|{token}',flush=True)
        end = time.monotonic()+600
        while time.monotonic()<end:
            server.settimeout(max(.01,end-time.monotonic()))
            raw,_ = server.accept()
            try:
                with raw:
                    raw.settimeout(5)
                    with ctx.wrap_socket(raw,server_side=True) as conn:
                        supplied, peer = receive(conn)
                        if not hmac.compare_digest(token,supplied) or time.monotonic()>=end:
                            continue
                        if protocol != 'wg':
                            if peer != 'ARAX2':
                                continue
                            server.close()
                            transport_pair(conn, ip, port, profile, protocol)
                            return
                        peer = checked_key(peer)
                        server.close()
                        save(peer,profile,port)
                        send(conn,[public,profile])
                        return
            except (ValueError,TypeError,OSError):
                if server.fileno()<0:
                    raise
    raise TimeoutError('Pairing expired')

def join():
    code = getpass.getpass('Pairing code: ') if sys.stdin.isatty() else input('Pairing code: ')
    version,host,p,pin,token = code.strip().split('|')
    ip, port = ipaddress.ip_address(host), int(p)
    if version not in ('ARAX1','ARAX2') or not 1<=port<=65535:
        raise ValueError('Invalid pairing code')
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # The code pins the exact DER certificate.
    with socket.create_connection((str(ip),port),timeout=8) as raw:
        with ctx.wrap_socket(raw) as conn:
            if not hmac.compare_digest(hashlib.sha256(conn.getpeercert(True)).hexdigest(),pin):
                raise ValueError('Wrong certificate')
            if version == 'ARAX2':
                send(conn, [token,'ARAX2'])
                protocol, profile, cert, secret = receive(conn)
                if protocol not in ('quic','tls') or profile not in ('Medium','High','Max'):
                    raise ValueError('Invalid transport')
                if len(bytes.fromhex(secret)) != 32:
                    raise ValueError('Invalid credential')
                ssl.PEM_cert_to_DER_cert(cert)
                save_transport(dict(role='client', host=str(ip), port=port, protocol=protocol,
                                    profile=profile, cert=cert, secret=secret))
                return
            send(conn,[token,public])
            peer, profile = receive(conn)
            if profile not in ('Medium','High','Max'):
                raise ValueError('Invalid profile')
            save(checked_key(peer),profile,port,f'[{ip}]' if ip.version==6 else str(ip))

os.umask(0o077)
try:
    if os.path.lexists('arax.conf'):
        raise FileExistsError('arax.conf already exists in this directory')
    private = run('wg','genkey')
    public = run('wg','pubkey',data=private+'\n')
    if sys.argv[1]=='iran':
        serve(sys.argv[2],int(sys.argv[3]),sys.argv[4],sys.argv[5])
    else:
        join()
except (OSError,ValueError,TypeError,EOFError,subprocess.CalledProcessError) as err:
    sys.exit(str(err))
