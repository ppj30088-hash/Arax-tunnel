#!/bin/sh
set -eu
cd "$(dirname "$0")"
admin() {
    if [ "$(id -u)" = 0 ]; then
        "$@"
    else
        sudo "$@"
    fi
}
if [ "$(id -u)" != 0 ] && ! command -v sudo >/dev/null; then
    echo 'System installation requires root or sudo.' >&2
    exit 1
fi
command -v apt-get >/dev/null || { echo 'Requires Debian or Ubuntu.' >&2; exit 1; }
set --
for pkg in ca-certificates curl python3 python3-venv openssl iproute2 iputils-ping iperf3 wireguard-tools rustc gcc libc6-dev; do
    if [ "$(dpkg-query -W -f='${db:Status-Status}' "$pkg" 2>/dev/null || true)" != installed ]; then
        set -- "$@" "$pkg"
    fi
done
if [ "$#" -gt 0 ]; then
    admin apt-get update </dev/null
    admin env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "$@" </dev/null
fi
build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT
trap 'exit 1' HUP INT TERM
/usr/bin/rustc --edition=2021 -O src/main.rs -o "$build/arax"
printf '0\n' | "$build/arax" >/dev/null
# Keep the QUIC dependency isolated from the distribution Python.
if ! /opt/arax/venv/bin/python3 -I -c 'import aioquic; assert aioquic.__version__ == "1.3.0"' 2>/dev/null; then
    admin /usr/bin/python3 -I -m venv /opt/arax/venv
    admin /opt/arax/venv/bin/python3 -I -m pip --isolated install --disable-pip-version-check --only-binary=:all: 'aioquic==1.3.0' </dev/null
fi
admin install -D -T -m 0644 src/transport.py /usr/local/lib/arax/transport.py
admin install -D -T -m 0755 "$build/arax" /usr/local/bin/arax
# Refresh an older per-user Cargo installation if it shadows the system binary.
old="$HOME/.local/bin/arax"
if [ -f "$old" ] && [ ! -L "$old" ] && grep -q '"arax ' "$HOME/.local/.crates.toml" 2>/dev/null; then
    install -T -m 0755 "$build/arax" "$old"
fi
echo 'Installed /usr/local/bin/arax'
if command -v arax >/dev/null; then
    echo 'Run arax to open the main menu.'
else
    echo 'Your PATH omits /usr/local/bin. Run /usr/local/bin/arax to open the main menu.'
fi
