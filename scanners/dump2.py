import capnp, zstandard as zstd, tempfile, os
capnp.remove_import_hook(); log=capnp.load('./schemas/log.capnp',imports=['./schemas'])
P='./work/a1/000000ec--2ca918d483--19/rlog.zst'
raw=zstd.ZstdDecompressor().stream_reader(open(P,'rb')).read()
tmp=tempfile.NamedTemporaryFile(delete=False,suffix='.bin'); tmp.write(raw); tmp.close()
ON=1187.337
recs=[];cs=[];rs=[];sd=[];ctl=[];brk=[]
WATCH={0x283,0x344,0x411,0x366,0x33e,0x320,0x226}
with open(tmp.name,'rb') as fh:
    for e in log.Event.read_multiple(fh):
        t=e.logMonoTime/1e9 - ON
        if not (-3.0 <= t <= 4.0): continue
        w=e.which()
        if w=='can':
            for c in e.can:
                if (c.src==1 and c.address==0x100) or (c.src==0 and c.address in WATCH):
                    recs.append((t,c.src,c.address,bytes(c.dat).hex()))
        elif w=='carState':
            x=e.carState; cs.append((t,x.vEgo,x.brakePressed,x.cruiseState.enabled))
        elif w=='selfdriveState':
            s=e.selfdriveState; sd.append((t,s.enabled,s.active,str(s.state)))
        elif w=='carControl':
            k=e.carControl; ctl.append((t,k.longActive,k.latActive))
        elif w=='radarState':
            l=e.radarState.leadOne; rs.append((t,l.present,round(l.dRel,2),round(l.vRel,2),round(l.vLeadK,2),bool(l.radar),l.radarTrackId))
os.unlink(tmp.name)

print("\n########## RAW DUMP 2: segment 000000ec--19, t in seconds relative to alarm onset (abs logMonoTime 1187.337) ##########")
print(f"### frame counts captured: can={len(recs)} carState={len(cs)} radarState={len(rs)} selfdriveState={len(sd)} carControl={len(ctl)}")
print("\n--- bus1 0x100 and bus0 PCS-relevant frames: every VALUE CHANGE ---")
prev={}
for t,s,a,d in sorted(recs):
    if prev.get((s,hex(a)))!=d:
        print(f"  t={t:+8.3f} bus{s} {hex(a):>6} = {d}"); prev[(s,hex(a))]=d

# NOTE: dedup must be CONSECUTIVE and PER STREAM. An earlier version deduped each
# stream against a global `seen` set over the whole window, which silently dropped
# any value that returned after changing away (e.g. carControl.longActive going
# True -> False -> True printed only the first True). That understated how long
# openpilot longitudinal was active before the alarm. Spotted by ds-sebastian.
print("\n--- carState (consecutive changes) ---")
prev=None
for t,v,b,en in cs:
    k=(round(v,2),b,en)
    if k!=prev: prev=k; print(f"  t={t:+8.3f} vEgo={v:6.2f} m/s  brakePressed={b}  cruiseEnabled={en}")

print("\n--- selfdriveState (consecutive changes) ---")
prev=None
for t,e,a,s in sd:
    k=(e,a,s)
    if k!=prev: prev=k; print(f"  t={t:+8.3f} enabled={e} active={a} state={s}")

print("\n--- carControl (consecutive changes) ---")
prev=None
for t,la,lt in ctl:
    k=(la,lt)
    if k!=prev: prev=k; print(f"  t={t:+8.3f} longActive={la} latActive={lt}")

print("\n--- radarState leadOne (every 4th sample) ---")
for r in rs[::4]:
    print(f"  t={r[0]:+8.3f} present={r[1]} dRel={r[2]:7.2f} vRel={r[3]:7.2f} vLeadK={r[4]:7.2f} radar={r[5]} trackId={r[6]}")
