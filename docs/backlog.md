# Backlog

Ideas that were weighed and set aside, with what would bring them back.

- **Kestrel's model sweep** (`tools/compat/` in zepp-kestrel: run the app on every watch model's emulator image) and **the watch faces' screenshot tooling** (`tools/emu/` in zepp-watch-faces). Each has one user. Move one here when a second project needs it.
- **A checksum for the emulator download.** `emu setup` fetches Zepp's simulator and firmware over HTTPS from Zepp's own hosts, which publish no checksums, and the firmware is whatever Zepp's device list names that day. Pinning our own would break setup with every firmware update.
- **Dropping the QEMU emulator for Zepp's Docker one** (README, "The Docker emulator"). Looked at on January 1, 2027, with simulator 2.1.4. Zepp's documentation mentions neither the Docker one nor an end to QEMU, and the app starts with QEMU; only a comment in the app's code calls it the legacy path. Move over when test values reach `@zos/sensor` there and it can stand in for a 4.2 watch, or when Zepp stops publishing QEMU images. Check both with each new simulator version: `emu set walkstep=1234` and a face that reads `Step.getCurrent()`, and a 5.0 feature with `{"method": "API_LEVEL", "value": "4.2"}` sent first.
