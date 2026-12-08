#!/usr/bin/env python3
"""Gera tráfego para popular o dashboard do Grafana durante a demonstração.

Uso:
    python scripts/generate_traffic.py                      # 60s, tráfego normal
    python scripts/generate_traffic.py --duration 120 --errors --slow
"""
import argparse
import json
import random
import time
import urllib.error
import urllib.request


def call(base, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:  # noqa: BLE001
        return f"falhou: {e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--duration", type=int, default=60, help="segundos")
    ap.add_argument("--rps", type=float, default=5, help="requisições por segundo")
    ap.add_argument("--errors", action="store_true", help="inclui /chaos/error (exige ENABLE_CHAOS=true)")
    ap.add_argument("--slow", action="store_true", help="inclui /chaos/slow (exige ENABLE_CHAOS=true)")
    a = ap.parse_args()

    call(a.base, "POST", "/rooms", {"number": "101", "room_type": "standard", "price_per_night": 200, "capacity": 2})
    end = time.time() + a.duration
    counts = {}
    while time.time() < end:
        choices = [("GET", "/health"), ("GET", "/rooms"), ("GET", "/rooms/1"), ("GET", "/rooms/9999"),
                   ("GET", "/reservations"), ("GET", "/rooms/1/availability?check_in=2027-01-10&check_out=2027-01-12")]
        if a.errors:
            choices += [("GET", "/chaos/error")] * 2
        if a.slow:
            choices.append(("GET", "/chaos/slow?seconds=1"))
        method, path = random.choice(choices)
        status = call(a.base, method, path)
        counts[status] = counts.get(status, 0) + 1
        time.sleep(1 / a.rps)
    print("Resumo por status HTTP:", counts)


if __name__ == "__main__":
    main()
