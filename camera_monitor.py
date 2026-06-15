#!/usr/bin/env python3
"""CCTV Camera Monitor.

Checks IP cameras / NVR by ICMP ping and an RTSP (TCP 554) port probe.
Standard library only.
"""
import argparse
import json
import platform
import socket
import subprocess
import time
from datetime import datetime
from pathlib import Path

CONFIG_FILE = Path(__file__).with_name("cameras.json")
LOG_FILE = Path(__file__).with_name("cctv-status.log")

GREEN, YELLOW, RED, RESET = "\033[92m", "\033[93m", "\033[91m", "\033[0m"
IS_WINDOWS = platform.system().lower() == "windows"


def load_config(path: Path):
    if not path.exists():
        raise SystemExit(
            f"Config not found: {path}\nCopy cameras.example.json to cameras.json."
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    default_port = int(data.get("rtsp_port", 554))
    cameras = []
    for cam in data.get("cameras", []):
        cameras.append(
            {
                "name": cam["name"],
                "ip": cam["ip"],
                "rtsp_port": int(cam.get("rtsp_port", default_port)),
            }
        )
    return cameras


def ping(ip: str, timeout: int = 1) -> bool:
    count_flag = "-n" if IS_WINDOWS else "-c"
    timeout_flag = "-w" if IS_WINDOWS else "-W"
    timeout_val = str(timeout * 1000) if IS_WINDOWS else str(timeout)
    cmd = ["ping", count_flag, "1", timeout_flag, timeout_val, ip]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=timeout + 2)
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


def check_rtsp(ip: str, port: int, timeout: float = 1.5) -> bool:
    """Return True if the RTSP/TCP port accepts a connection."""
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except OSError:
        return False


def classify(cam):
    reachable = ping(cam["ip"])
    if not reachable:
        return "OFFLINE", "no ping"
    if cam["rtsp_port"] <= 0:
        return "ONLINE", "ping ok"
    if check_rtsp(cam["ip"], cam["rtsp_port"]):
        return "ONLINE", "ping ok | rtsp ok"
    return "NO-STREAM", "ping ok | rtsp down"


def log_change(name, ip, status):
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"{stamp}  {status:<9}  {name} ({ip})\n")


def render(results):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\nCCTV CAMERA MONITOR — {now}")
    print("-" * 64)
    healthy = 0
    color = {"ONLINE": GREEN, "NO-STREAM": YELLOW, "OFFLINE": RED}
    for name, ip, status, detail in results:
        if status == "ONLINE":
            healthy += 1
        c = color.get(status, RESET)
        print(f"  {c}{status:<9}{RESET}  {name:<13} {ip:<15} {detail}")
    print("-" * 64)
    print(f"{healthy}/{len(results)} cameras fully healthy")


def run_cycle(cameras, last_state):
    results = []
    for cam in cameras:
        status, detail = classify(cam)
        key = cam["ip"]
        if last_state.get(key) not in (None, status):
            log_change(cam["name"], cam["ip"], status)
        last_state[key] = status
        results.append((cam["name"], cam["ip"], status, detail))
    render(results)


def main():
    parser = argparse.ArgumentParser(description="Monitor IP cameras / NVR health.")
    parser.add_argument("--interval", type=int, default=60, help="seconds between sweeps")
    parser.add_argument("--once", action="store_true", help="run one sweep and exit")
    args = parser.parse_args()

    cameras = load_config(CONFIG_FILE)
    last_state = {}

    if args.once:
        run_cycle(cameras, last_state)
        return

    print(f"Monitoring {len(cameras)} cameras every {args.interval}s. Ctrl+C to stop.")
    try:
        while True:
            run_cycle(cameras, last_state)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
