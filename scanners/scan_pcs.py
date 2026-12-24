#!/usr/bin/env python3
"""Scan archived RAV4 rlogs for PCS/AEB evidence Seb's docs/16 Goal-2 item 3 asks for.

Signature (from ars510-radar docs/15): 0x100 on bus 1 with byte 0 == 0x02 is the radar's
PCS alarm flag. Correlates on the car bus (bus 0) with 0x283 PCSNOCHG, 0x344 PCSALM,
0x411 FCW. The other non-zero 0x100 is the FF FF power-up frame (ignore).

Also collects: per-segment speed histogram (time above 20 m/s = highway coverage for T13),
radar-bus frame presence (0x235/237/239), and engagement.

Read-only. Never writes into the archive.
"""
import os, sys, glob, json, tempfile
import zstandard as zstd
import capnp

capnp.remove_import_hook()
LOG = "./schemas/log.capnp"
log = capnp.load(LOG, imports=["./schemas"])

FILES = sorted(glob.glob("./work/a*/*/rlog.zst"))

def iter_msgs(path):
    with open(path, "rb") as f:
        raw = zstd.ZstdDecompressor().stream_reader(f).read()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".bin")
    tmp.write(raw); tmp.close()
    try:
        with open(tmp.name, "rb") as fh:
            for evt in log.Event.read_multiple(fh):
                yield evt
    finally:
        os.unlink(tmp.name)

def main():
    out = {"segments": 0, "files_missing": [], "alarms": [], "seg_stats": [],
           "totals": {"0x100_frames": 0, "bus1_addrs": {}, "moving_s": 0.0,
                      "above20_s": 0.0, "engaged_s": 0.0, "logged_s": 0.0}}
    T = out["totals"]
    for i, p in enumerate(FILES):
        seg = os.path.relpath(p, "./work")
        try:
            n100 = 0
            alarm_on = False
            alarm_start = None
            last_t = None
            v_hist = {}
            bus1 = {}
            engaged_s = 0.0
            moving_s = 0.0
            above20_s = 0.0
            logged_s = 0.0
            prev_t = None
            dt_last = 0.0
            long_s = 0.0
            for evt in iter_msgs(p):
                which = evt.which()
                if which == "can":
                    for c in evt.can:
                        if c.src == 1:
                            bus1[c.address] = bus1.get(c.address, 0) + 1
                            if c.address == 0x100:
                                n100 += 1
                                dat = bytes(c.dat)
                                if len(dat) >= 1 and dat[0] == 0x02:
                                    if not alarm_on:
                                        alarm_on = True
                                        alarm_start = evt.logMonoTime / 1e9
                                else:
                                    if alarm_on:
                                        out["alarms"].append({
                                            "segment": seg, "t_start_s": round(alarm_start, 3),
                                            "t_end_s": round(evt.logMonoTime / 1e9, 3),
                                            "dur_s": round(evt.logMonoTime / 1e9 - alarm_start, 3)})
                                        alarm_on = False
                elif which == "selfdriveState":
                    if evt.selfdriveState.enabled:
                        engaged_s += dt_last if dt_last else 0.0
                elif which == "carState":
                    cs = evt.carState
                    t = evt.logMonoTime / 1e9
                    dt_last = 0.0
                    if prev_t is not None:
                        dt = t - prev_t
                        if 0 < dt < 1.0:
                            logged_s += dt
                            dt_last = dt
                            v = cs.vEgo
                            if v > 0.5:
                                moving_s += dt
                            if v >= 20.0:
                                above20_s += dt
                    prev_t = t
                elif which == "carControl":
                    if evt.carControl.longActive:
                        long_s += dt_last if dt_last else 0.0
            if alarm_on:
                out["alarms"].append({"segment": seg, "t_start_s": round(alarm_start, 3),
                                      "t_end_s": None, "dur_s": None, "note": "open at segment end"})
            out["segments"] += 1
            T["0x100_frames"] += n100
            for a, n in bus1.items():
                T["bus1_addrs"][hex(a)] = T["bus1_addrs"].get(hex(a), 0) + n
            T["moving_s"] += moving_s
            T["above20_s"] += above20_s
            T["engaged_s"] += engaged_s
            T["long_s"] = T.get("long_s", 0.0) + long_s
            T["logged_s"] += logged_s
            out["seg_stats"].append({"segment": seg, "logged_s": round(logged_s, 1),
                                     "moving_s": round(moving_s, 1), "above20_s": round(above20_s, 1),
                                     "engaged_s": round(engaged_s, 1), "long_s": round(long_s, 1),
                                     "n100": n100,
                                     "bus1": {hex(k): v for k, v in sorted(bus1.items())}})
            if i % 50 == 0:
                print(f"[{i+1}/{len(FILES)}] {seg}", flush=True)
        except Exception as e:
            out["files_missing"].append({"segment": seg, "error": f"{type(e).__name__}: {e}"})
            print(f"ERR {seg}: {type(e).__name__}: {e}", flush=True)
    T["moving_s"] = round(T["moving_s"], 1)
    T["above20_s"] = round(T["above20_s"], 1)
    T["engaged_s"] = round(T["engaged_s"], 1)
    T["logged_s"] = round(T["logged_s"], 1)
    T["moving_h"] = round(T["moving_s"] / 3600, 3)
    T["above20_h"] = round(T["above20_s"] / 3600, 3)
    T["engaged_h"] = round(T["engaged_s"] / 3600, 3)
    T["logged_h"] = round(T["logged_s"] / 3600, 3)
    with open("./work/pcs_scan.json", "w") as f:
        json.dump(out, f, indent=1)
    print("\n==== SUMMARY ====")
    print("segments scanned:", out["segments"], "errors:", len(out["files_missing"]))
    print("totals:", json.dumps({k: v for k, v in T.items() if k != "bus1_addrs"}, indent=1))
    print("distinct bus1 addrs:", len(T["bus1_addrs"]))
    print("PCS ALARMS FOUND:", len(out["alarms"]))
    for a in out["alarms"][:40]:
        print("  ", a)

main()
