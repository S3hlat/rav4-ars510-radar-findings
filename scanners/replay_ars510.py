#!/usr/bin/env python3
"""Replay ds-sebastian's ARS510 ACC-target radar interface (commaai/opendbc#3860)
over our archived 2025 RAV4 rlogs (fw 8821F0R03100, radar CAN filter).

Mirrors _update_ars510() from the PR diff, decoding per his docs/05 layout:
frame treated as one big-endian integer, bit 0 = LSB of byte 7.

Metrics per segment: reports (new radar cycles), points, clears, counter-mismatch
drops, canError, radarUnavailableTemporary (fault>=2), track switches.
Read-only on the archive. Results -> ./archive/ars510_replay_results.json
"""
import os, sys, glob, json, tempfile, time
import zstandard as zstd
import capnp
from multiprocessing import Pool

capnp.remove_import_hook()
LOG = "./schemas/log.capnp"
log = capnp.load(LOG, imports=["./schemas"])

FILES = sorted(glob.glob("./archive/a*/*/rlog.zst"))

def be(d):  # frame as big-endian integer, bit0 = LSB of byte7
    return int.from_bytes(d, "big")

def rng(v, hi, lo):  # extract bits hi..lo inclusive
    return (v >> lo) & ((1 << (hi - lo + 1)) - 1)

# --- signal layout (docs/05, frame-integer bits) ---
def dec235(d):
    v = be(d)
    return {"COUNTER": rng(v, 55, 52), "STATE": rng(v, 51, 48),
            "REL_SPEED": rng(v, 39, 29) * 0.125 - 128, "TARGET_ID": rng(v, 5, 0)}

def dec237(d):
    v = be(d)
    return {"COUNTER": rng(v, 55, 52), "LONG_DIST": rng(v, 51, 39) * 0.025,
            "LAT_DIST": rng(v, 38, 27) * 0.01 - 20, "PRESENT": rng(v, 10, 10)}

def dec239(d):
    v = be(d)
    return {"COUNTER": rng(v, 55, 52), "TIMESTAMP": rng(v, 34, 3),
            "CLASS": rng(v, 51, 48)}

def dec196(d):
    v = be(d)
    return {"RADAR_FAULT": rng(v, 48, 48)}

DEC = {0x235: dec235, 0x237: dec237, 0x239: dec239, 0x196: dec196}

CAN_VALID_WINDOW = 0.2  # s; approximation of rcp.can_valid

def replay_segment(path):
    with open(path, "rb") as f:
        raw = zstd.ZstdDecompressor().stream_reader(f).read()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".bin")
    tmp.write(raw); tmp.close()
    m = {"segment": os.path.relpath(path, "./archive"),
         "logged_s": 0.0, "moving_s": 0.0, "engaged_s": 0.0,
         "reports": 0, "points": 0, "clears": 0, "mismatch_drops": 0,
         "can_error": 0, "fault_reports": 0, "fault_stretches": [],
         "track_switches": 0, "new_tracks": 0,
         "distinct_target_ids": set(), "vrel_hist": {}, "drel_max": 0.0,
         "cycle_dt_ms": [], "decoder_sanity": {}}
    fault_stretch = None
    last_bus1_t = None
    last = {}          # addr -> (t_log, decoded dict)
    last_cycle = None  # radar TIMESTAMP of last emitted report
    tried_cycle = None # radar TIMESTAMP of last counter-mismatch attempt
    fault_cycles = 0
    track_id = None
    prev_target_id = None
    prev_report_t = None
    prev_t = None
    dt_last = 0.0
    enabled = False
    v20 = False
    try:
        with open(tmp.name, "rb") as fh:
            for evt in log.Event.read_multiple(fh):
                w = evt.which()
                if w == "can":
                    t = evt.logMonoTime / 1e9
                    if last_bus1_t is not None:
                        pass
                    for c in evt.can:
                        if c.src != 1:
                            continue
                        last_bus1_t = t
                        a = c.address
                        if a in DEC:
                            last[a] = (t, DEC[a](bytes(c.dat)))
                        if a == 0x239:
                            ts = last[a][1]["TIMESTAMP"]
                            if ts == last_cycle:
                                continue
                            can_valid = last_bus1_t is not None and (t - last_bus1_t) < CAN_VALID_WINDOW \
                                and all(a2 in last and (t - last[a2][0]) < CAN_VALID_WINDOW for a2 in (0x235, 0x237, 0x239, 0x196))
                            if can_valid and not (last[0x235][1]["COUNTER"] == last[0x237][1]["COUNTER"] == last[0x239][1]["COUNTER"]):
                                # mirror the PR: do not consume the cycle; retry on the next 50 Hz repeat
                                if ts != tried_cycle:
                                    tried_cycle = ts
                                    m["mismatch_drops"] += 1
                                continue
                            last_cycle = ts
                            m["reports"] += 1
                            if enabled:
                                m["reports_engaged"] = m.get("reports_engaged", 0) + 1
                                if v20:
                                    m["reports_engaged20"] = m.get("reports_engaged20", 0) + 1
                            if prev_report_t is not None:
                                dt = (t - prev_report_t) * 1000.0
                                if 40 < dt < 100:
                                    m["cycle_dt_ms"].append(dt)
                            prev_report_t = t
                            if not can_valid:
                                m["can_error"] += 1
                            elif fault_cycles >= 2:
                                m["fault_reports"] += 1
                            elif last[0x235][1]["STATE"] == 5 and last[0x237][1]["PRESENT"]:
                                m["points"] += 1
                                if enabled:
                                    m["points_engaged"] = m.get("points_engaged", 0) + 1
                                    if v20:
                                        m["points_engaged20"] = m.get("points_engaged20", 0) + 1
                                tid = last[0x235][1]["TARGET_ID"]
                                m["distinct_target_ids"].add(tid)
                                if tid != prev_target_id:
                                    m["track_switches"] += 1
                                prev_target_id = tid
                                vr = last[0x235][1]["REL_SPEED"]
                                dr = last[0x237][1]["LONG_DIST"]
                                m["drel_max"] = max(m["drel_max"], dr)
                                b = min(9, max(-9, int(vr)))
                                m["vrel_hist"][b] = m["vrel_hist"].get(b, 0) + 1
                            else:
                                m["clears"] += 1
                                prev_target_id = None
                        elif a == 0x196:
                            flt = last[a][1]["RADAR_FAULT"] if a in last else 0
                            if flt:
                                fault_cycles += 1
                                if fault_cycles == 2:
                                    fault_stretch = t
                            else:
                                if fault_stretch is not None:
                                    m["fault_stretches"].append(round(t - fault_stretch, 3))
                                    fault_stretch = None
                                fault_cycles = 0
                elif w == "carState":
                    cs = evt.carState
                    t = evt.logMonoTime / 1e9
                    dt_last = 0.0
                    if prev_t is not None:
                        dt = t - prev_t
                        if 0 < dt < 1.0:
                            m["logged_s"] += dt
                            dt_last = dt
                            if cs.vEgo > 0.5:
                                m["moving_s"] += dt
                            v20 = cs.vEgo >= 20.0
                    prev_t = t
                elif w == "selfdriveState":
                    if evt.selfdriveState.enabled:
                        m["engaged_s"] += dt_last if dt_last else 0.0
                    enabled = evt.selfdriveState.enabled
    except Exception as e:
        m["error"] = f"{type(e).__name__}: {e}"
    finally:
        os.unlink(tmp.name)
    if fault_stretch is not None:
        m["fault_stretches"].append(("open", 0))
    m["distinct_target_ids"] = sorted(m["distinct_target_ids"])
    dts = m.pop("cycle_dt_ms")
    m["cycle_dt_median_ms"] = round(sorted(dts)[len(dts)//2], 2) if dts else None
    return m

def main():
    t0 = time.time()
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    shard = FILES[lo:hi]
    out = [replay_segment(p) for p in shard]
    with open(f"./archive/replay_shard_{lo}_{hi}.json", "w") as f:
        json.dump(out, f)
    print(f"shard {lo}-{hi}: {len(out)} segs in {time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()
