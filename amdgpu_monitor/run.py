"""AMD GPU Monitor: amdgpu_top JSON -> Home Assistant sensors over MQTT.

amdgpu_top samples every `sample_ms`; every `publish_seconds` this script
publishes the average and the peak GPU load of that window, so short bursts
(e.g. face recognition) show up even at a slow publish rate.
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request

import paho.mqtt.client as mqtt

PREFIX = "amdgpu_monitor"
DISCOVERY = "homeassistant"


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def load_options():
    with open("/data/options.json") as f:
        return json.load(f)


def mqtt_service():
    token = os.environ.get("SUPERVISOR_TOKEN", "")
    req = urllib.request.Request(
        "http://supervisor/services/mqtt",
        headers={"Authorization": "Bearer " + token},
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)["data"]


def val(section, key):
    """Return the number in {"value": n, "unit": u}, or None."""
    if not isinstance(section, dict):
        return None
    item = section.get(key)
    if isinstance(item, dict):
        item = item.get("value")
    return item if isinstance(item, (int, float)) else None


def first(*values):
    for v in values:
        if v is not None:
            return v
    return None


def read_sample(dev):
    act = dev.get("gpu_activity") or {}
    vram = dev.get("VRAM") or {}
    sens = dev.get("Sensors") or {}
    return {
        "gfx": val(act, "GFX"),
        "media": val(act, "MediaEngine"),
        "memory_activity": val(act, "Memory"),
        "vram_used": val(vram, "Total VRAM Usage"),
        "vram_total": val(vram, "Total VRAM"),
        "gtt_used": val(vram, "Total GTT Usage"),
        "edge_temp": first(val(sens, "Edge Temperature"), val(sens, "Edge")),
        "power": first(val(sens, "Average Power"), val(sens, "Input Power"),
                       val(sens, "GFX Power")),
        "sclk": val(sens, "GFX_SCLK"),
        "cpu_tctl": val(sens, "CPU Tctl"),
    }


# key, name, unit, device_class, icon, precision
SENSORS = [
    ("gfx_avg", "GPU load", "%", None, "mdi:expansion-card", 0),
    ("gfx_peak", "GPU load peak", "%", None, "mdi:expansion-card-variant", 0),
    ("media", "Media engine load", "%", None, "mdi:video", 0),
    ("memory_activity", "Memory controller load", "%", None, "mdi:memory", 0),
    ("vram_used", "VRAM used", "MiB", "data_size", "mdi:memory", 0),
    ("gtt_used", "GTT used", "MiB", "data_size", "mdi:memory", 0),
    ("edge_temp", "GPU temperature", "°C", "temperature", None, 0),
    ("power", "GPU power", "W", "power", None, 1),
    ("sclk", "GPU clock", "MHz", "frequency", None, 0),
    ("cpu_tctl", "CPU temperature (Tctl)", "°C", "temperature", None, 0),
]


class Publisher:
    def __init__(self, opts):
        self.opts = opts
        svc = mqtt_service()
        try:
            self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                      client_id="amdgpu_monitor")
        except AttributeError:  # paho-mqtt 1.x
            self.client = mqtt.Client(client_id="amdgpu_monitor")
        if svc.get("username"):
            self.client.username_pw_set(svc["username"], svc.get("password"))
        self.avail = PREFIX + "/availability"
        self.client.will_set(self.avail, "offline", retain=True)
        self.client.on_connect = self.on_connect
        self.client.reconnect_delay_set(1, 30)
        self.client.connect_async(svc["host"], int(svc["port"]), keepalive=60)
        self.client.loop_start()
        self.discovered = set()
        log("MQTT broker %s:%s" % (svc["host"], svc["port"]))

    def on_connect(self, client, userdata, *args):
        log("MQTT connected")
        client.publish(self.avail, "online", retain=True)
        self.discovered = set()  # resend discovery after a reconnect

    def discovery(self, uid, devname, keys):
        dev = {
            "identifiers": [uid],
            "name": devname,
            "manufacturer": "AMD",
            "model": devname,
            "sw_version": "amdgpu_top",
        }
        state_topic = "%s/%s/state" % (PREFIX, uid)
        for key, name, unit, dclass, icon, prec in SENSORS:
            if key not in keys:
                continue
            cfg = {
                "name": name,
                "unique_id": "%s_%s" % (uid, key),
                "state_topic": state_topic,
                "value_template": "{{ value_json.%s }}" % key,
                "unit_of_measurement": unit,
                "state_class": "measurement",
                "availability_topic": self.avail,
                "suggested_display_precision": prec,
                "device": dev,
            }
            if dclass:
                cfg["device_class"] = dclass
            if icon:
                cfg["icon"] = icon
            self.client.publish("%s/sensor/%s/%s/config" % (DISCOVERY, uid, key),
                                json.dumps(cfg), retain=True)
        self.discovered.add(uid)
        log("discovery sent for %s: %s" % (devname, ", ".join(sorted(keys))))

    def publish(self, uid, payload):
        self.client.publish("%s/%s/state" % (PREFIX, uid), json.dumps(payload))


def json_stream(proc):
    """Yield JSON objects from amdgpu_top's stdout (one or more per line)."""
    dec = json.JSONDecoder()
    buf = ""
    for line in proc.stdout:
        buf += line
        while True:
            buf = buf.lstrip()
            if not buf:
                break
            try:
                obj, end = dec.raw_decode(buf)
            except ValueError:
                break  # incomplete; wait for more
            buf = buf[end:]
            yield obj


def stderr_logger(proc):
    for line in proc.stderr:
        log("amdgpu_top: " + line.rstrip())


def main():
    opts = load_options()
    pub = Publisher(opts)
    cmd = ["amdgpu_top", "-J", "-s", str(opts["sample_ms"])]
    if not opts["performance_counters"]:
        cmd.append("--no-pc")
    log("running: " + " ".join(cmd))
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, bufsize=1)
    threading.Thread(target=stderr_logger, args=(proc,), daemon=True).start()

    windows = {}   # uid -> list of samples since the last publish
    names = {}     # uid -> device name
    last_pub = time.monotonic()
    got_any = False
    for obj in json_stream(proc):
        devices = obj.get("devices") or []
        for dev in devices:
            info = dev.get("Info") or {}
            uid = "amdgpu_" + re.sub(r"[^0-9a-z]", "_",
                                     str(info.get("PCI", "0")).lower())
            if uid not in names:
                names[uid] = info.get("DeviceName") or "AMD GPU"
                log("device: %s (%s)" % (names[uid], info.get("PCI")))
                for sec in ("gpu_activity", "VRAM", "Sensors"):
                    if isinstance(dev.get(sec), dict):
                        log("  %s keys: %s" % (sec, ", ".join(sorted(dev[sec].keys()))))
            if opts["debug"]:
                log("sample %s: %s" % (uid, json.dumps(
                    {k: dev.get(k) for k in ("gpu_activity", "VRAM", "Sensors")})))
            windows.setdefault(uid, []).append(read_sample(dev))
            got_any = True

        now = time.monotonic()
        if now - last_pub < opts["publish_seconds"]:
            continue
        last_pub = now
        if not got_any:
            log("no AMD GPU found by amdgpu_top (amdgpu driver, /dev/dri render node)")
            continue
        for uid, window in windows.items():
            if not window:
                continue
            latest = window[-1]
            gfx = [s["gfx"] for s in window if s["gfx"] is not None]
            out = {k: v for k, v in latest.items() if v is not None and k != "gfx"}
            if gfx:
                out["gfx_avg"] = round(sum(gfx) / len(gfx), 1)
                out["gfx_peak"] = max(gfx)
            for k in ("media", "memory_activity"):
                vals = [s[k] for s in window if s[k] is not None]
                if vals:
                    out[k] = round(sum(vals) / len(vals), 1)
            windows[uid] = []
            if uid not in pub.discovered:
                pub.discovery(uid, names[uid], set(out.keys()))
            pub.publish(uid, out)

    code = proc.wait()
    log("amdgpu_top exited with code %s (no AMD GPU, or no access to /dev/dri?)" % code)
    sys.exit(1)


if __name__ == "__main__":
    main()
