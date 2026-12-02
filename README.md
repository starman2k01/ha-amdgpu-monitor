# AMD Radeon GPU Monitor for Home Assistant

A Home Assistant app (add-on) that shows how busy your AMD GPU is, as ordinary Home Assistant sensors.

It runs [amdgpu_top](https://github.com/Umio-Yasuno/amdgpu_top) inside the app and publishes the readings over MQTT, so the sensors appear by themselves (MQTT discovery).

Built for Home Assistant OS boxes that run GPU work locally: face recognition, speech-to-text, LLMs, video decoding.

## Supported hardware

Any GPU that uses Linux's **amdgpu** driver:

- **Ryzen integrated graphics (APUs):** Vega (Ryzen 2000–5000), Radeon 660M / 680M (Ryzen 6000), 760M / 780M (Ryzen 7040 / 8040), 880M / 890M (Ryzen AI 300).
- **Radeon graphics cards:** RX 400/500 (Polaris), Vega, RX 5000 / 6000 / 7000 / 9000 (RDNA 1–4).

Not supported: Intel and NVIDIA GPUs. amdgpu_top reads AMD's own driver counters, which other vendors don't have.

Tested on a Ryzen 7 6800H (Radeon 680M) with Home Assistant OS 18.4 (kernel 6.18).

## Why not Glances or System Monitor?

- **System Monitor** has no GPU sensors.
- **Glances** shows GPU memory and temperature. Its GPU load is a single snapshot taken every few seconds, so short bursts are easy to miss.

This app samples the GPU twice a second and reports both the **average** and the **peak** load over each interval. A one-second burst still shows as a spike.

## Install

1. Install the **Mosquitto broker** app and the **MQTT** integration, if you don't have them already.
2. Add this repository: **Settings → Apps → App store → ⋮ → Repositories**, then paste `https://github.com/starman2k01/ha-amdgpu-monitor`.
3. Install **AMD Radeon GPU Monitor**, then start it.
4. The sensors appear under **Settings → Devices & services → MQTT**, on a device named after your GPU (for example "AMD Radeon 680M").

## Sensors

One device per GPU, with these sensors (each shown only if your GPU reports it):

| Sensor | Meaning |
|---|---|
| GPU load | Average graphics/compute load over the publish interval (%) |
| GPU load peak | Highest load in that interval (%) |
| Media engine load | Video decode/encode engine load (%) |
| Memory controller load | Memory activity (%), on cards that report it |
| VRAM used / GTT used | GPU memory in use (MiB) |
| GPU temperature | Edge temperature |
| GPU power | Average or input power (W) |
| GPU clock | Current shader clock (MHz) |
| CPU temperature (Tctl) | APUs only |

Options, logs and troubleshooting are in [DOCS.md](amdgpu_monitor/DOCS.md).

## Credits and license

- amdgpu_top by Umio-Yasuno (MIT). The app downloads its official static release binary, pinned to one version and checked against its SHA-256.
- This repository: MIT, see [LICENSE](LICENSE). It isn't affiliated with AMD or the Home Assistant project.
