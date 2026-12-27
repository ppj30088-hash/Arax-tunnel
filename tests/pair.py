import os, pathlib, subprocess as sp, socket, tempfile
binary = pathlib.Path('target/debug/arax').resolve()
with tempfile.TemporaryDirectory() as d:
    root = pathlib.Path(d)
    a,b = root/'a',root/'b'
    a.mkdir()
    b.mkdir()
    curl=root/'curl'
    curl.write_text('#!/bin/sh\necho 192.0.2.1\n')
    curl.chmod(0o700)
    os.environ['PATH']=d+':'+os.environ['PATH']
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    server=sp.Popen([binary],cwd=a,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
    try:
        server.stdin.write(f'1\nn\nbad\n127.0.0.1\n0\n{port}\n\n\n')
        server.stdin.close()
        code=next(line.strip() for line in server.stdout if line.startswith('ARAX1|'))
        assert code.startswith(f'ARAX1|127.0.0.1|{port}|')
        def client(code):
            return sp.run([binary],cwd=b,input='2\n'+code+'\n0\n',text=True,capture_output=True,timeout=12)
        assert 'Setup failed' in client(code+'x').stderr
        assert not (b/'arax.conf').exists()
        assert 'Saved arax.conf' in client(code).stdout
        assert server.wait(timeout=5)==0
        for local,peer in ((a,b),(b,a)):
            path=local/'arax.conf'
            assert path.stat().st_mode & 0o777 == 0o600
            key=path.read_text().split('PrivateKey = ')[1].splitlines()[0]
            pub=sp.check_output(['wg','pubkey'],input=key+'\n',text=True).strip()
            assert pub in (peer/'arax.conf').read_text()
            assert 'High' in path.read_text()
        assert 'already exists' in client(code).stderr
        print('Pairing tests passed')
    finally:
        if server.poll() is None:
            server.kill()
