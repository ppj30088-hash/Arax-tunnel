"""Management tools for the local Arax interface."""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

config = pathlib.Path('arax.conf')
backup = pathlib.Path('arax.conf.bak')
interface = pathlib.Path('/sys/class/net/arax')


def run(*args):
    subprocess.run(args, check=True)


def peer():
    if not interface.exists():
        raise ValueError('Start the arax interface first with option 03.')
    result = subprocess.check_output(['ip', '-4', '-o', 'addr', 'show', 'dev', 'arax'], text=True)
    for address, target in [('1', '2'), ('2', '1')]:
        if f'inet 10.77.0.{address}/32 ' in result:
            return '10.77.0.' + target
    raise ValueError('No matching Arax peer address.')


def wg_failure(verb, output):
    # Never echo config parser errors or hook commands. Both can include secrets.
    data = output.lower()
    reasons = [
        ('already exists', 'Interface arax already exists. Check option 03 > Status before starting it again.'),
        ('is not a wireguard interface', 'arax is absent or not a WireGuard interface. Check ip link show arax.'),
        ('address already in use', 'UDP listen port in use. Check sudo ss -lunp for conflicts.'),
        ('operation not permitted', 'Network operation denied. Check CAP_NET_ADMIN and host restrictions.'),
        ('permission denied', 'Permission denied. Check file permissions and host security policy.'),
        ('unknown device type', 'WireGuard device unavailable. Check kernel and host WireGuard support.'),
        ('protocol not supported', 'Protocol unsupported. Check kernel WireGuard support.'),
        ('operation not supported', 'Unsupported operation. Check kernel and virtual network support.'),
        ('file exists', 'Address or route conflict. Inspect ip addr and ip route before changing routes.'),
        ('key is not the correct', 'Invalid WireGuard key format. Check the original pairing configuration privately.'),
        ('line unrecognized', 'Unrecognized WireGuard configuration line. Review arax.conf privately.'),
        ('configuration parsing error', 'Invalid WireGuard configuration. Review arax.conf privately.'),
        ('command not found', 'Missing system command. Verify iproute2 and wireguard-tools are installed.'),
    ]
    detail = next((msg for tag, msg in reasons if tag in data),
                  'Unclassified error. Review wg-quick output locally before sharing anything.')
    stage = 'initial checks'
    for line in data.splitlines():
        if line.startswith('[#] ip link delete') and verb == 'up':
            break  # Ignore the cleanup after a failed start.
        if line.startswith('[#] '):
            stage = next((label for tag, label in [
                ('ip link add', 'create interface'), ('wg setconf', 'apply WireGuard configuration'),
                ('ip -4 address', 'assign IPv4 address'), ('ip -6 address', 'assign IPv6 address'),
                ('ip link set', 'activate link'), ('ip -4 route', 'set IPv4 route'),
                ('ip -6 route', 'set IPv6 route'), ('ip link delete', 'remove interface')
            ] if line[4:].startswith(tag)), 'network setup')
    return f'wg-quick {verb} failed during {stage}. {detail}'


def change_interface(verb):
    result = subprocess.run(['wg-quick', verb, str(config.absolute())],
                            env=dict(os.environ, LC_ALL='C'), stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors='replace')
    if result.returncode:
        raise ValueError(wg_failure(verb, result.stdout))
    print('Interface arax is up. Check the handshake in Status.' if verb == 'up'
          else 'Interface arax stopped.')


def manage_transport(action, protocol):
    unit = 'arax-transport.service'
    print('Transport:', 'QUIC' if protocol == 'quic' else 'TCP + TLS 1.3', flush=True)
    if action == '1':
        run('systemctl', 'show', unit, '-p', 'ActiveState', '-p', 'SubState', '-p', 'Result')
        return
    if action not in ('2', '3'):
        return
    if os.geteuid() != 0:
        raise ValueError('Run sudo arax in this configuration directory.')
    if action == '3':
        if input('Stop the system Arax transport? Type YES: ') == 'YES':
            run('systemctl', 'stop', unit)
        return
    if interface.exists():
        raise ValueError('Interface arax already exists. Stop the previous tunnel first.')
    if config.is_symlink() or not config.is_file():
        raise ValueError('Use a regular arax.conf file.')
    if input('Start this trusted configuration? Type YES: ') != 'YES':
        return
    python = '/usr/bin/python3'
    if protocol == 'quic':
        python = '/opt/arax/venv/bin/python3'
        if not pathlib.Path(python).exists():
            raise ValueError('QUIC runtime missing. Reinstall Arax.')
    run('systemd-run', '--unit='+unit, '--collect', '--property=Type=exec',
        '--property=NoNewPrivileges=yes', '--property=CapabilityBoundingSet=CAP_NET_ADMIN CAP_NET_BIND_SERVICE CAP_DAC_READ_SEARCH',
        '--property=ProtectSystem=strict', '--property=PrivateTmp=yes',
        python, '-I', '/usr/local/lib/arax/transport.py', str(config.absolute()))
    time.sleep(1)
    if not interface.exists():
        raise ValueError('Check /dev/net/tun and journalctl -u arax-transport -n 20.')
    print('Interface created. Use option 05 to check peer connectivity.')


def manage():
    action = input('[1] Status  [2] Start  [3] Stop  [0] Back > ').strip()
    if config.is_file() and not config.is_symlink():
        with config.open() as stream:
            if stream.read(1) == '{':
                stream.seek(0)
                protocol = json.load(stream).get('protocol')
                if protocol not in ('quic', 'tls'):
                    raise ValueError('Unsupported protocol')
                manage_transport(action, protocol)
                return
    if action == '1':
        os.environ["WG_HIDE_KEYS"] = "always"
        run('wg', 'show', 'arax')
    elif action in ('2', '3'):
        if not config.is_file() or config.is_symlink():
            raise ValueError('Open Arax in the directory containing your own arax.conf.')
        if os.geteuid() != 0:
            raise ValueError('Start and stop require root. Use sudo wg-quick up or down with your trusted config.')
        verb = 'up' if action == '2' else 'down'
        print('wg-quick can run commands from this file as root:', config.absolute())
        if input('Type YES only if you trust this file: ') == 'YES':
            change_interface(verb)


def copy_config():
    action = input('[1] Backup  [2] Restore  [0] Back > ').strip()
    if action not in ('1', '2'):
        return
    src, dst = (config, backup) if action == '1' else (backup, config)
    if action == '2' and interface.exists():
        raise ValueError('Stop arax before restoring.')
    if src.is_symlink() or not src.is_file() or src.stat().st_uid != os.geteuid():
        raise ValueError('Expected a regular file owned by you: ' + str(src))
    os.umask(0o077)
    with src.open('rb') as source, dst.open('xb') as dest:
        shutil.copyfileobj(source, dest)
    print('Saved', dst, '— keep this private. Existing files are never replaced.')


def monitor():
    fields = [interface/'statistics'/name for name in ('rx_bytes', 'tx_bytes')]
    if not interface.exists():
        raise ValueError('Interface arax is down.')
    print('Live traffic for 10 seconds (Ctrl+C to stop)', flush=True)
    for _ in range(10):
        rx, tx = [int(f.read_text()) for f in fields]
        print(f'RX {rx:,} bytes    TX {tx:,} bytes', flush=True)
        time.sleep(1)


def speed():
    target = peer()
    action = input('[1] Receive one test  [2] Send test  [0] Back > ').strip()
    if action == '1':
        local = '10.77.0.1' if target.endswith('.2') else '10.77.0.2'
        run('timeout', '60', 'iperf3', '-s', '-1', '-B', local)
    elif action == '2':
        run('iperf3', '-c', target, '-t', '5')


def main(choice):
    if choice == '3':
        manage()
    elif choice == '4':
        print('Listening TCP and UDP sockets. Port forwarding is not available yet.')
        run('ss', '-lntu')
    elif choice == '5':
        run('ping', '-I', 'arax', '-c', '3', '-W', '2', peer())
    elif choice == '6':
        speed()
    elif choice == '7':
        monitor()
    elif choice == '8':
        copy_config()
    elif choice == '9':
        run('journalctl', '--no-pager', '-n', '30', '-k', '--grep=arax|wireguard')
    elif choice == '10':
        print('Update from your terminal (rollback is not available yet):')
        print('curl -fsSL https://raw.githubusercontent.com/ppj30088-hash/Arax-tunnel/main/get.sh | sh')
    elif choice == '11':
        print('Stop the interface first. To remove the system binary, run in your terminal:')
        print('sudo rm /usr/local/bin/arax')
        print('Configuration, backups and any older local installation will remain.')


try:
    main(sys.argv[1])
except (ValueError, OSError, subprocess.CalledProcessError) as err:
    print('Arax:', err, file=sys.stderr)
except (KeyboardInterrupt, EOFError):
    pass
