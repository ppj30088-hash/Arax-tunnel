"""Management tools for the local Arax interface."""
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


def manage():
    action = input('[1] Status  [2] Start  [3] Stop  [0] Back > ').strip()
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
            run('wg-quick', verb, str(config.absolute()))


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
