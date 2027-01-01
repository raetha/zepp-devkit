/**
 * Zepp's second emulator: one generic watch per screen size, run in Docker (`emu setup --docker`,
 * `emu start --docker`). It has what the newest API levels add and starts in seconds, but feeds no
 * test values to a face's sensors and is no particular watch, so it's an addition to the QEMU
 * emulator in emu.mjs, not a replacement. See the zepp-devkit README, "The Docker emulator".
 */
import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const BASE_URL = 'https://upload-cdn.zepp.com/zeppos/simulator/docker';
const CONTAINER = 'zepp-devkit-emu';
export const IMAGE = 'zepp-devkit-emu';
export const PORT = 17833;
export const DISPLAY = ':98';                // not :99, where the QEMU emulator's display is
/** Each screen's name in Zepp's list: its size, and the watch whose package goes on it. */
export const SCREENS = {
  '480x480': { size: [480, 480], source: 11141376 },    // Balance 3
  '466x466': { size: [466, 466], source: 10092800 },    // Active 2
  '390x450': { size: [390, 450], source: 9830656 },     // Active 2 Square
  '432x514': { size: [432, 514], source: 11206915 },    // Bip Max
  lyon: { size: [480, 480], source: 9568512 },          // Balance 2
};
// QEMU's key names (emu key ret) -> X's
const KEYS = { ret: 'Return', home: 'Home', end: 'End', backspace: 'BackSpace', up: 'Up', down: 'Down' };
export const keyName = (k) => KEYS[k] || k;

const docker = (args, opts = {}) => execFileSync('docker', args, { stdio: ['ignore', 'pipe', 'inherit'], ...opts }).toString().trim();

function needDocker() {
  const r = spawnSync('docker', ['version', '--format', '{{.Server.Version}}'], { encoding: 'utf8' });
  if (r.error) throw new Error('needs Docker: https://docs.docker.com/engine/install/');
  if (r.status) throw new Error(`Docker isn't running, or this user can't use it:\n${r.stderr.trim()}`);
}

export function screenOf(args) {
  const i = args.indexOf('--screen');
  const screen = i >= 0 ? args[i + 1] : '480x480';
  if (!SCREENS[screen]) throw new Error(`unknown screen ${screen}; known: ${Object.keys(SCREENS).join(' ')}`);
  return screen;
}

// Zepp's image plus libfaketime, which is how the clock starts at --time. Its start script has
// no option for that, so the line that runs the simulator gets it in front.
const DOCKERFILE = (from) => `FROM ${from}
RUN dpkg --add-architecture i386 && apt-get update -q && apt-get install -y -q --no-install-recommends libfaketime:i386 && rm -rf /var/lib/apt/lists/*
RUN sed -i 's|^  "\${SIM_BIN}" |  env \${SIM_TIME:+LD_PRELOAD=/usr/lib/i386-linux-gnu/faketime/libfaketimeMT.so.1 FAKETIME_DONT_FAKE_MONOTONIC=1 "FAKETIME=@\${SIM_TIME}"} "\${SIM_BIN}" |' /opt/zepp-simulator/scripts/run_simulator.sh && grep -q SIM_TIME /opt/zepp-simulator/scripts/run_simulator.sh
`;

export class DockerEmulator {
  constructor(emuDir, download) {
    this.dir = path.join(emuDir, 'docker');
    this.state = path.join(this.dir, 'running.json');
    this.logs = path.join(this.dir, 'logs');
    this.download = download;
  }

  /** What `start` noted ({screen, face}), or null when this emulator isn't the one in use. */
  running() { try { return JSON.parse(fs.readFileSync(this.state, 'utf8')); } catch { return null; } }

  note(more) { fs.writeFileSync(this.state, JSON.stringify({ ...this.running(), ...more })); }

  /** A watch's folder: its firmware and its state, unpacked from <screen>.zip beside it. */
  watch(screen) { return path.join(this.dir, screen); }

  async setup(screen) {
    needDocker();
    fs.mkdirSync(this.dir, { recursive: true });
    if (spawnSync('docker', ['image', 'inspect', IMAGE], { stdio: 'ignore' }).status) {
      const zip = path.join(this.dir, 'image.zip');
      await this.download(`${BASE_URL}/simulator.latest.zip`, zip);
      const x = path.join(this.dir, 'image');
      fs.rmSync(x, { recursive: true, force: true });
      execFileSync('unzip', ['-q', zip, '-d', x]);
      const loaded = docker(['load', '-i', path.join(x, fs.readdirSync(x)[0])]).match(/Loaded image(?: ID)?: (\S+)/);
      if (!loaded) throw new Error("docker load didn't name the image");
      docker(['tag', loaded[1], `${IMAGE}:zepp`]);          // build can only start FROM a name
      docker(['build', '-q', '-t', IMAGE, '-'], { input: DOCKERFILE(`${IMAGE}:zepp`), stdio: ['pipe', 'pipe', 'inherit'] });
      fs.rmSync(x, { recursive: true, force: true });
      fs.rmSync(zip);
    }
    if (!fs.existsSync(path.join(this.watch(screen), 'vmmc.bin'))) {
      const list = JSON.parse(execFileSync('curl', ['-fsSL', `${BASE_URL}/device-list.json`]).toString());
      if (!list.devices[screen]) throw new Error(`Zepp's list doesn't have ${screen}: ${Object.keys(list.devices).join(' ')}`);
      const zip = `${this.watch(screen)}.zip`;
      if (!fs.existsSync(zip)) await this.download(list.devices[screen].file, zip);
      this.unpack(screen);
    }
    console.log(`Docker emulator ready (${screen}): zepp-devkit emu start --docker${screen === '480x480' ? '' : ` --screen ${screen}`}`);
  }

  unpack(screen) {
    const to = this.watch(screen);
    const x = `${to}.tmp`;
    for (const d of [x, to]) fs.rmSync(d, { recursive: true, force: true });
    execFileSync('unzip', ['-q', `${to}.zip`, '-d', x]);
    const elf = execFileSync('find', [x, '-name', '*.elf']).toString().trim().split('\n')[0];
    if (!elf) throw new Error(`no emulator in ${to}.zip`);
    fs.chmodSync(elf, 0o755);
    fs.renameSync(path.dirname(elf), to);
    fs.rmSync(x, { recursive: true, force: true });
  }

  /** Create the container. The caller waits for its port. Zepp's settings ask for --privileged,
   * which hands the container the machine; it runs as well without. */
  launch(screen, time) {
    needDocker();
    if (!fs.existsSync(path.join(this.watch(screen), 'vmmc.bin'))) throw new Error(`not set up: zepp-devkit emu setup --docker${screen === '480x480' ? '' : ` --screen ${screen}`}`);
    spawnSync('docker', ['rm', '-f', CONTAINER], { stdio: 'ignore' });
    fs.rmSync(this.logs, { recursive: true, force: true });
    fs.mkdirSync(this.logs, { recursive: true });
    fs.mkdirSync('/tmp/.X11-unix', { recursive: true });
    const [w, h] = SCREENS[screen].size;
    docker(['run', '-d', '--name', CONTAINER, '--shm-size', '1g',
      '-p', `127.0.0.1:${PORT}:${PORT}`,
      '-v', '/tmp/.X11-unix:/tmp/.X11-unix', '-v', `${this.watch(screen)}:/opt/zepp-simulator/binary`, '-v', `${this.logs}:/var/log/zepp-simulator`,
      '-e', `DISPLAY=${DISPLAY}`, '-e', `SCREEN_WIDTH=${w}`, '-e', `SCREEN_HEIGHT=${h}`, '-e', 'SIM_START_MAX_ATTEMPTS=3',
      ...(time ? ['-e', `SIM_TIME=${time}`] : []), IMAGE]);
    this.note({ screen, face: null });
  }

  /** Why the container ended, or null while it runs. */
  ended() {
    if (spawnSync('docker', ['inspect', '-f', '{{.State.Running}}', CONTAINER], { encoding: 'utf8' }).stdout?.trim() === 'true') return null;
    const logs = spawnSync('docker', ['logs', '--tail', '15', CONTAINER], { encoding: 'utf8' });
    return `${logs.stdout || ''}${logs.stderr || ''}`.trim() || 'the container is gone';
  }

  stop() {
    spawnSync('docker', ['rm', '-f', CONTAINER], { stdio: 'ignore' });
    fs.rmSync(this.state, { force: true });
  }

  get log() { return path.join(this.logs, 'simulator.log'); }
}
