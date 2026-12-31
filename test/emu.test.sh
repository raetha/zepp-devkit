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
