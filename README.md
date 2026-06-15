# CCTV Camera Monitor

A small **Python** tool that watches IP cameras and an NVR for availability. For
each camera it does a quick ICMP ping **and** a TCP check on the RTSP port (554),
logs any downtime, and prints a status table — so you know a camera dropped
*before* you need the footage.

Standard library only (no pip install required).

## Why

Cameras and NVRs fail quietly: a PoE port dies, a cable gets knocked loose, a
unit reboots. This catches it early and keeps a record of outages.

## Features

- Reads cameras from `cameras.json`
- ICMP reachability + RTSP/TCP port-554 health check
- Logs every state change to `cctv-status.log`
- Clear **ONLINE / OFFLINE / NO-STREAM** status table
- Configurable check interval

## Usage

```bash
cp cameras.example.json cameras.json   # then edit with your cameras
python camera_monitor.py --once        # single sweep
python camera_monitor.py --interval 60 # continuous, every 60s
```

### cameras.json format

```json
{
  "rtsp_port": 554,
  "cameras": [
    { "name": "Entrance",   "ip": "192.168.20.11" },
    { "name": "Warehouse",  "ip": "192.168.20.12" },
    { "name": "NVR",        "ip": "192.168.20.10", "rtsp_port": 0 }
  ]
}
```

> Set `"rtsp_port": 0` on a device (e.g. the NVR) to ping it only and skip the
> stream check.

## Example output

```
CCTV CAMERA MONITOR — 2026-06-15 14:10:02
----------------------------------------------------------------
  ONLINE     Entrance      192.168.20.11   ping ok | rtsp ok
  OFFLINE    Warehouse     192.168.20.12   no ping
  NO-STREAM  Loading Bay   192.168.20.13   ping ok | rtsp down
  ONLINE     NVR           192.168.20.10   ping ok
----------------------------------------------------------------
2/4 cameras fully healthy
```

## License

MIT — see [LICENSE](LICENSE).
