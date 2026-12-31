# Backlog

Ideas that were weighed and set aside, with what would bring them back.

- **Kestrel's model sweep** (`tools/compat/` in zepp-kestrel: run the app on every watch model's emulator image) and **the watch faces' screenshot tooling** (`tools/emu/` in zepp-watch-faces). Each has one user. Move one here when a second project needs it.
- **A checksum for the emulator download.** `emu setup` fetches Zepp's simulator and firmware over HTTPS from Zepp's own hosts, which publish no checksums, and the firmware is whatever Zepp's device list names that day. Pinning our own would break setup with every firmware update.
