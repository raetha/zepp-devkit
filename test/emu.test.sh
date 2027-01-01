#!/usr/bin/env bash
# `emu start` says at once why QEMU stopped, instead of waiting for a watch that never boots.
# A fake QEMU and `ws` package: no download, no display.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

mkdir -p "$T/bin" "$T/node_modules/ws" "$T/tools/.emu/qemu" "$T/tools/.emu/fw"
echo '{}' > "$T/package.json"
cat > "$T/node_modules/ws/index.js" <<'JS'
module.exports = class extends require('node:events') {
  constructor() { super(); setImmediate(() => this.emit('error', new Error('refused'))); }
};
JS
touch "$T/tools/.emu/fw/norflash.bin" "$T/tools/.emu/fw/main.elf"
printf '#!/bin/sh\necho "libmissing.so.0: cannot open shared object file" >&2\nexit 127\n' > "$T/tools/.emu/qemu/qemu-system-arm"
printf '#!/bin/sh\nexit 0\n' > "$T/bin/Xvfb"
chmod +x "$T/tools/.emu/qemu/qemu-system-arm" "$T/bin/Xvfb"

cd "$T"
if out=$(PATH="$T/bin:$PATH" timeout 40 node "$ROOT/zepp_devkit/emu/emu.mjs" start 2>&1); then
  echo "FAIL: start succeeded"; exit 1
fi
for want in "QEMU stopped (exit code 127)" "libmissing.so.0"; do
  if ! grep -qF "$want" <<<"$out"; then echo "FAIL: no \"$want\" in: $out"; exit 1; fi
done
echo "ok: emu start reports why QEMU stopped"

# The Docker emulator: a fake docker and a `ws` that answers. What the container gets, and that
# every later command goes to it until `stop`.
cat > "$T/node_modules/ws/index.js" <<'JS'
const fs = require('fs');
module.exports = class extends require('node:events') {
  constructor(url) { super(); this.url = url; setImmediate(() => this.emit('open')); }
  send(m, done) { fs.appendFileSync(process.env.CALLS, `ws ${this.url} ${m}\n`); done(); }
  close() {}
  terminate() {}
};
JS
cat > "$T/bin/docker" <<'SH'
#!/bin/sh
echo "docker $*" >> "$CALLS"
case "$1 $2" in
  "inspect -f") [ -n "${DIED:-}" ] && echo false || echo true ;;
  "logs --tail") echo "no space left on device" ;;
esac
SH
cat > "$T/bin/xdotool" <<'SH'
#!/bin/sh
echo "xdotool $DISPLAY $*" >> "$CALLS"
SH
chmod +x "$T/bin/docker" "$T/bin/xdotool"
mkdir -p "$T/tools/.emu/docker/466x466"
touch "$T/tools/.emu/docker/466x466/vmmc.bin"
export CALLS="$T/calls"
emu() { PATH="$T/bin:$PATH" timeout 40 node "$ROOT/zepp_devkit/emu/emu.mjs" "$@" 2>&1; }
has() { if ! grep -qF -- "$1" "$CALLS"; then echo "FAIL: no \"$1\" in:"; cat "$CALLS"; exit 1; fi; }
fails() { # text command...: the command fails and says so
  local want=$1 out; shift
  if out=$(emu "$@"); then echo "FAIL: emu $* succeeded"; exit 1; fi
  if ! grep -qF -- "$want" <<<"$out"; then echo "FAIL: no \"$want\" in: $out"; exit 1; fi
}

: > "$CALLS"
fails "not set up: zepp-devkit emu setup --docker" start --docker
fails "unknown screen 454x454" start --docker --screen 454x454
DIED=1 fails "no space left on device" start --docker --screen 466x466
emu start --docker --screen 466x466 --time 2026-10-15T10:08:00 >/dev/null
has "SIM_TIME=2026-10-15 10:08:00"
has "-p 127.0.0.1:17833:17833"
has "SCREEN_WIDTH=466"
has "$T/tools/.emu/docker/466x466:/opt/zepp-simulator/binary"
fails "emu stop first" start
fails "isn't available on the Docker emulator" save-base
fails "no face yet" face
emu rest >/dev/null
has 'ws ws://127.0.0.1:17833/SIMULATOR {"method":"ScreenRest"}'
emu key ret >/dev/null
has "xdotool :98 key Return"
emu tap 100 200 >/dev/null
has "xdotool :98 mousemove 100 200"
emu stop >/dev/null
: > "$CALLS"
emu rest >/dev/null
has 'ws ws://127.0.0.1:7833/SIMULATOR {"method":"ScreenRest"}'
emu tap 100 200 >/dev/null
has "xdotool :99 mousemove 100 225"
echo "ok: the Docker emulator gets its settings, and the commands until stop"
