# Backlog

Ideas that were weighed and set aside, with what would bring them back.

- **Kestrel's model sweep** (`tools/compat/` in zepp-kestrel: run the app on every watch model's emulator image) and **the watch faces' screenshot tooling** (`tools/emu/` in zepp-watch-faces). Each has one user. Move one here when a second project needs it.
- **A checksum for the emulator download.** `emu setup` fetches Zepp's simulator and firmware over HTTPS from Zepp's own hosts, which publish no checksums, and the firmware is whatever Zepp's device list names that day. Pinning our own would break setup with every firmware update.
- **Zepp's second emulator, for API level 5.0.** Since simulator 2.1.4 Zepp's app can also run the firmware in Docker (found and tried on January 1, 2027). It isn't a Balance 3, but it is the only image that offers a level above 4.4. What's known:
  - `https://upload-cdn.zepp.com/zeppos/simulator/docker/device-list.json` lists one package per screen size (480x480, 466x466, 390x450, 432x514, and `lyon`, the Balance 2) and the API levels the app lets you pick, 1.0 to 5.0. `simulator.latest.zip` beside it is the Docker image (`docker load`), `docker-compose.yaml` its settings.
  - It takes the same messages as `emu.mjs` sends, on port 17833 instead of 7833, plus `{"method": "API_LEVEL", "value": "5.0"}`, which changed nothing we could see: with 4.2 chosen, the 5.0 features were all still there and a face asking for 5.0 still installed. So it can't stand in for an older watch. It shows a build's own compressed images, so `prepare.py`'s picture swap isn't needed. Of the test values, the weather reached a face and the steps, calories and heart rate didn't. It's ready in about 10 seconds on a GitHub runner, and its touch input is the X display `:99` (share `/tmp/.X11-unix`), with no menu bar above the screen.
  - It calls itself an Amazfit Balance with one button, so it says nothing about the Balance 3's five buttons or its sensors.
  - Worth adding as `emu start --api 5.0` once a project needs more than 4.4. Until then the Balance 2 image stays the default.
