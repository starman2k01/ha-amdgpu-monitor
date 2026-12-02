# AMD Radeon GPU Monitor

Publishes AMD GPU load, peak load, VRAM, temperature, power and clock to Home Assistant over MQTT, using [amdgpu_top](https://github.com/Umio-Yasuno/amdgpu_top).

## Requirements

- An AMD GPU on the amdgpu driver: Ryzen integrated graphics or a Radeon card.
- The Mosquitto broker app and the MQTT integration. The app finds the broker by itself.

## Options

| Option | Default | Meaning |
|---|---|---|
| `publish_seconds` | 5 | How often the sensors update. Each update carries the average and the peak of that interval. |
| `sample_ms` | 500 | How often amdgpu_top samples the GPU. |
| `performance_counters` | false | Read the GRBM performance counters too. Off by default, because amdgpu_top warns this can stop an APU's power saving. GPU load comes from the driver's metrics either way. |
| `debug` | false | Log every raw sample. |

## How it works

The app runs `amdgpu_top -J` (JSON mode) with access to the GPU device nodes (`video: true`). It groups the samples into windows of `publish_seconds`. Then it publishes one MQTT message per GPU to `amdgpu_monitor/<gpu>/state`, with discovery configs under `homeassistant/sensor/...`.

When the app stops, an availability topic marks the sensors unavailable.

## Troubleshooting

- **"no AMD GPU found":** the host has no AMD GPU on the amdgpu driver, or the GPU is passed through to a VM. Check that `/dev/dri/renderD128` exists on the host.
- **No sensors:** check that the MQTT integration is set up, and that the app log shows `MQTT connected` and `discovery sent`.
- **Temperatures in °F:** Home Assistant converts to your unit system. The app sends °C.
- **Per-program GPU use** isn't available. An app can't see other apps' processes, so the sensors show whole-GPU totals.
