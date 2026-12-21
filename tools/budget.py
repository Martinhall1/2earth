"""Check Codex window usage. Exit 0 continue, 2 wrap up, 3 unknown."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

STATE = Path("build/autonomy/budget.json")


def snapshot():
    requests = [
        dict(id=1, method="initialize", params=dict(clientInfo=dict(name="earth_budget", version="1"))),
        dict(method="initialized"),
        dict(id=2, method="account/rateLimits/read"),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        with subprocess.Popen(["codex", "app-server"], text=True, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              env=dict(os.environ, CODEX_SQLITE_HOME=tmp)) as proc:
            try:
                proc.stdin.write("".join(json.dumps(r) + "\n" for r in requests))
                proc.stdin.flush()
                time.sleep(2)
                out, _ = proc.communicate(timeout=15)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
    for line in out.splitlines():
        reply = json.loads(line)
        if reply.get("id") == 2 and "result" in reply:
            data = reply["result"]["rateLimits"]
            if data.get("spendControlReached") or data.get("rateLimitReachedType"):
                raise ValueError("account limit reached")
            return {k: data[k] for k in ("primary", "secondary") if data.get(k)}
    raise ValueError("no quota reading")


def decision(base, current, now):
    if not base or base.keys() != current.keys():
        raise ValueError("missing or changed windows")
    ratios = []
    for key, old in base.items():
        new = current[key]
        if (old["resetsAt"] != new["resetsAt"] or new["resetsAt"] <= now
                or old["windowDurationMins"] != new["windowDurationMins"]):
            raise ValueError("window reset or changed")
        a, b = old["usedPercent"], new["usedPercent"]
        if not 0 <= a <= b <= 100:
            raise ValueError("invalid or decreasing usage")
        ratios.append(100 if a == 100 else 100 * (b - a) / (100 - a))
    return max(ratios)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["start", "check", "renew"])
    args = parser.parse_args()
    try:
        if args.action == "start" and STATE.exists():
            raise ValueError("existing budget: use check")
        current = snapshot()
        base = current if args.action != "check" else json.loads(STATE.read_text())
        ratio = decision(base, current, time.time())
        if args.action != "check":
            STATE.parent.mkdir(parents=True, exist_ok=True)
            temp = STATE.with_suffix(".tmp")
            temp.write_text(json.dumps(base))
            temp.replace(STATE)
        print(f"Max share of initial remaining window used: {ratio:.2f}%")
        if ratio >= 18:
            print("WRAP UP: 20% soft limit, reserve 2% for checkpoint")
            return 2
        return 0
    except (ValueError, OSError, TypeError, KeyError, AttributeError, subprocess.SubprocessError) as e:
        print(f"PAUSE: cannot verify quota ({type(e).__name__})")
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
