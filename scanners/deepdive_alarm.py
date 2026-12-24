#!/usr/bin/env python3
"""Deep-dive the single 0x100=0x02 PCS alarm candidate in segment 000000ec--2ca918b7--19.

Seb's confirmed signature (ars510-radar docs/15):
  0x100 byte0 -> 0x02 on bus 1, in the SAME CAN tick as 0x283 PCSNOCHG and 0x411 FCW on bus 0,
  with 0x344 PCSALM within ~41 ms. Clears back to 0. The other non-zero 0x100 is the FF FF
  power-up frame (must be excluded).
Also: 0x366 byte1 bit2 carries the same alarm on the car bus.
"""
import capnp, zstandard as zstd, tempfile, os, json
capnp.remove_import_hook()
log = capnp.load('./schemas/log.capnp', imports=['./schemas'])

P = './work/a1/000000ec--2ca918d483--19/rlog.zst'
WATCH_BUS1 = {0x100, 0x195, 0x196, 0x235, 0x237, 0x239}
WATCH_BUS0 = {0x283, 0x344, 0x411, 0x366, 0x33E, 0x320, 0xB4}

with open(P, 'rb') as f:
    raw = zstd.ZstdDecompressor().stream_reader(f).read()
tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.bin'); tmp.write(raw); tmp.close()

events = []          # every 0x100 value change on bus 1
t0 = None
win = []             # all can frames inside the alarm window
all100 = {}
vel = []
leads = []
try:
    with open(tmp.name, 'rb') as fh:
        for evt in log.Event.read_multiple(fh):
            t = evt.logMonoTime / 1e9
            if t0 is None: t0 = t
            w = evt.which()
            if w == 'can':
                for c in evt.can:
                    if c.src == 1 and c.address == 0x100:
                        dat = bytes(c.dat)
                        k = dat.hex()
                        all100[k] = all100.get(k, 0) + 1
                        events.append((t - t0, k))
                    if (c.src == 1 and c.address in WATCH_BUS1) or (c.src == 0 and c.address in WATCH_BUS0):
                        win.append((t - t0, c.src, c.address, bytes(c.dat).hex()))
            elif w == 'carState':
                vel.append((t - t0, evt.carState.vEgo, evt.carState.cruiseState.enabled))
            elif w == 'radarState':
                rs = evt.radarState
                l1 = rs.leadOne
                leads.append((t - t0, l1.present, round(l1.dRel, 2), round(l1.vRel, 2), bool(l1.radar)))
finally:
    os.unlink(tmp.name)

print("=== all distinct 0x100 payloads on bus 1 (count) ===")
for k, n in sorted(all100.items(), key=lambda x: -x[1]):
    print(f"  {k}  x{n}")

# find the alarm window
alarm_t = None
for tt, k in events:
    if k.startswith('02'):
        alarm_t = tt; break
clear_t = None
if alarm_t is not None:
    for tt, k in events:
        if tt > alarm_t and not k.startswith('02'):
            clear_t = tt; break
print(f"\n=== alarm onset t={alarm_t}  clear t={clear_t} ===")

if alarm_t is not None:
    lo, hi = alarm_t - 2.0, (clear_t or alarm_t + 2) + 2.0
    print(f"\n--- bus1 0x100 transitions near window ---")
    for tt, k in events:
        if lo <= tt <= hi:
            print(f"  t={tt:9.3f}  0x100 = {k}")
    print(f"\n--- car-bus (src0) frames in window, unique value changes ---")
    prev = {}
    for tt, src, addr, dat in win:
        if src == 0 and lo <= tt <= hi:
            key = hex(addr)
            if prev.get(key) != dat:
                print(f"  t={tt:9.3f}  bus{src} {key} = {dat}")
                prev[key] = dat
    print(f"\n--- ego speed / cruise around alarm ---")
    for tt, v, en in vel:
        if lo <= tt <= hi and abs((tt - alarm_t) * 10) < 40:
            print(f"  t={tt:9.3f}  vEgo={v:6.2f} m/s ({v*3.6:5.1f} km/h) cruiseEnabled={en}")
    print(f"\n--- radarState leadOne around alarm ---")
    for tt, pres, dRel, vRel, rad in leads:
        if lo <= tt <= hi:
            print(f"  t={tt:9.3f}  present={pres} dRel={dRel:7.2f} vRel={vRel:7.2f} radarMatched={rad}")

# how many 0x100 frames total, and what fraction is the FF FF powerup
print(f"\ntotal 0x100 frames in segment: {sum(all100.values())}")
print(f"distinct payloads: {len(all100)}")
