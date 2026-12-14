"""Verify real sensor updates and optionally observe relay cycles in a running local gateway."""

import argparse
import json
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen


SENSORS = ("temperature", "humidity", "light")
DEVICES = ("desk-main", "relay-s3")


def read_state(port):
    with urlopen(f"http://127.0.0.1:{port}/api/state", timeout=2) as response:
        state = json.load(response)
    if state["mode"] != "hardware":
        raise RuntimeError("Gateway cần chạy ở mode hardware.")
    return state


def check_state(state, since, channels, source):
    waiting = []
    if state["transport"]["status"] != "connected":
        waiting.append("USB Serial chưa kết nối")

    devices = {device["id"]: device for device in state["devices"]}
    for name in DEVICES:
        device = devices.get(name, {})
        if not device.get("online") or device.get("simulated") is not False:
            waiting.append(f"{name} chưa online với phần cứng thật")

    real_samples = [
        row for row in state["history"]
        if row["ts"] >= since and row.get("simulated") is False
    ]
    for key in SENSORS:
        times = {row["ts"] for row in real_samples if key in row}
        if key not in state["sensors"] or len(times) < 2:
            waiting.append(f"{key} cần hai mẫu mới và còn hạn")

    cycles = {channel: {"on": None, "off": None} for channel in channels}
    pending = set()
    for command in sorted(state["commands"], key=lambda cmd: (cmd["created"], cmd["updated"])):
        channel = command["params"]["channel"]
        if channel not in cycles:
            continue
        if command["status"] == "pending":
            pending.add(channel)
        if command["created"] < since or command["status"] != "acknowledged":
            continue
        if source and command["source"] != source:
            continue
        cycle = cycles[channel]
        if command["params"]["value"]:
            cycle["on"] = command["id"]
            cycle["off"] = None
        elif cycle["on"]:
            cycle["off"] = command["id"]
    for channel, cycle in cycles.items():
        if not cycle["off"] or state["relays"].get(str(channel)) is not False or channel in pending:
            waiting.append(f"OUT{channel} cần ACK bật, ACK tắt và trạng thái cuối OFF")

    return waiting, cycles


def verify(port, channels, source, wait):
    since = read_state(port)["ts"]
    if channels:
        outputs = ", ".join(f"OUT{channel}" for channel in channels)
        print(f"Bấm Bật rồi Tắt từng kênh {outputs} sau khi dòng này hiện ra.", flush=True)
    deadline = time.monotonic() + wait
    last_waiting = None
    while True:
        state = read_state(port)
        waiting, cycles = check_state(state, since, channels, source)
        if not waiting:
            print("PASS — USB Serial, hai bo thật và số đo từ hai cảm biến.")
            for key in SENSORS:
                print(f"  {key}: {state['sensors'][key]}")
            for channel, cycle in cycles.items():
                print(f"  OUT{channel} — ACK bật {cycle['on']}, ACK tắt {cycle['off']}")
            if cycles:
                print("ACK xác nhận GPIO. Quan sát trực tiếp đèn, quạt hoặc tiếp điểm khi thao tác.")
            return
        if waiting != last_waiting:
            print("Đang chờ " + ", ".join(waiting), flush=True)
            last_waiting = waiting
        if time.monotonic() >= deadline:
            raise RuntimeError("Hết thời gian. " + ", ".join(waiting))
        time.sleep(0.4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--channels", type=int, nargs="+", choices=range(1, 5), default=[])
    parser.add_argument("--source", choices=("dashboard", "coreiot"))
    parser.add_argument("--wait", type=int, help="Thời gian chờ tính bằng giây")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or (args.wait is not None and args.wait <= 0):
        parser.error("Cần cổng hợp lệ và thời gian chờ lớn hơn 0.")
    if args.source and not args.channels:
        parser.error("--source chỉ áp dụng khi chọn --channels.")
    wait = args.wait or (90 if args.channels else 15)
    try:
        verify(args.port, list(dict.fromkeys(args.channels)), args.source, wait)
    except (RuntimeError, URLError, OSError) as exc:
        print(f"FAIL — {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
