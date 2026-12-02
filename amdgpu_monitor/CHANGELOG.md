# Changelog

## 0.2.0

- First public release.
- amdgpu_top 0.11.5: the official static release binary, pinned and checked by SHA-256. Runs on Alpine 3.24.
- Every AMD GPU in the machine gets its own device and sensors.
- GPU device nodes are mapped with `video: true`.

## 0.1.1

- GPU temperature sensor fixed.

## 0.1.0

- First version: GPU load (average and peak), media engine, VRAM, GTT, temperature, power, clock and CPU Tctl over MQTT discovery.
