import runpy
import sys
import subprocess
from unittest.mock import patch

with patch.object(sys, 'argv', ['menu', '0']):
    change = runpy.run_path('src/menu.py')['change_interface']

for text, expected in [
    ('wg-quick: `arax\' already exists', 'already exists'),
    ('RTNETLINK answers: Operation not permitted', 'CAP_NET_ADMIN'),
    ('Error: Unknown device type.', 'WireGuard device unavailable'),
    ('Address already in use', 'UDP listen port'),
    ('RTNETLINK answers: File exists', 'route conflict'),
    ('Key is not the correct length or format: secret', 'key format'),
    ('PrivateKey = secret', 'Unclassified'),
]:
    log = '[#] wg setconf arax /dev/fd/63\n' + text + '\n[#] ip link delete dev arax'
    with patch('subprocess.run', return_value=subprocess.CompletedProcess([], 1, log)):
        try:
            change('up')
        except ValueError as exc:
            assert expected in str(exc) and 'secret' not in str(exc)
            assert 'apply WireGuard configuration' in str(exc)
        else:
            raise AssertionError('Expected failure')
print('Diagnostics tests passed')
