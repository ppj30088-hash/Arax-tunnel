from pathlib import Path
import subprocess
import tempfile

binary = Path('target/debug/arax').resolve()
with tempfile.TemporaryDirectory() as root:
    config = Path(root) / 'arax.conf'
    config.write_text('private fixture')
    def menu(keys):
        return subprocess.run([binary], cwd=root, input=keys, text=True,
                              capture_output=True, check=True, timeout=8)
    view = menu('00\n').stdout
    assert all(f'[{i:02}]' in view for i in range(12))
    assert 'Location' not in view and 'Recommended' not in view
    assert 'Select 00 to 11' in menu('12\n00\n').stderr
    result = menu('08\n1\n10\n11\n00\n')
    assert 'private fixture' not in result.stdout
    assert 'get.sh' in result.stdout and 'sudo rm' in result.stdout
    backup = Path(str(config)+'.bak')
    assert backup.stat().st_mode & 0o777 == 0o600
    assert backup.read_bytes() == config.read_bytes()
    if not Path('/sys/class/net/arax').exists():
        assert 'File exists' in menu('8\n2\n0\n').stderr
        config.unlink()
        menu('08\n2\n00\n')
        assert backup.read_bytes() == config.read_bytes()
    print('Menu tests passed')
