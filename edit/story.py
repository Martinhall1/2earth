"""Isolated storyboard prototype. No changes to the production frame cache."""
import argparse
import json
import math
from pathlib import Path
from sim.contact import solve
from sim.shape import at


def compile_story(config):
    fps = config["fps"]
    if type(fps) is not int or fps <= 0:
        raise ValueError("invalid fps")
    contact = solve()
    frames, names = [], set()
    previous = -contact
    for name, camera, seconds, start, end in config["shots"]:
        start = -contact if start == "release" else start
        count = round(seconds * fps)
        if (name in names or count < 2 or previous is None or not previous <= start
                or (end is not None and not start < end)
                or (start < 0 and (end is None or end > 0))):
            raise ValueError(f"invalid shot {name}")
        names.add(name)
        for i in range(count):
            # Reserve the last approach frame for contact, never duplicate it.
            if end is None:
                t = None
            elif end == 0 and i == count - 1:
                t = 0.
            else:
                u = (i + int(start >= 0)) / (count - int(end == 0))
                t = start + (end - start) * u
            frames.append(dict(frame=len(frames), shot=name, local=i, camera=camera,
                               jump=i == 0 and start > previous, t_s=t,
                               status="simulation" if t is not None and t <= 0 else "placeholder"))
        previous = end
    approach = [r for r in frames if r["status"] == "simulation"]
    if not approach or approach[-1]["t_s"] != 0:
        raise ValueError("missing contact")
    phase = None
    for row in reversed(approach):
        state = at(contact + row["t_s"])
        physical = state["bodies"][0]["spin_rad"]
        # Anchor at contact and integrate capped angular motion backwards.
        if phase is None:
            phase = physical
        else:
            phase -= min(next_spin - physical, math.radians(24) / fps)
        next_spin = physical
        row.update(state=state, display_spin_a_rad=phase,
                   illustrative_spin=abs(phase - physical) > 1e-8)
    return frames


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shot")
    parser.add_argument("--config", default="config/story.json")
    args = parser.parse_args()
    frames = compile_story(json.loads(Path(args.config).read_text()))
    if args.shot:
        frames = [r for r in frames if r["shot"] == args.shot]
        if not frames:
            parser.error("unknown shot")
    for row in frames:
        print(json.dumps(row, allow_nan=False))
