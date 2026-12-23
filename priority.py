"""Reserve the first uplink window for the primary before overlapping reserve votes."""
from pathlib import Path
import hashlib
import runpy

src=Path("submission/ConsensusCandidate/Specs/Das.lean")
runpy.run_path(str(Path(__file__).with_name("early.py")))
data=src.read_bytes()
assert hashlib.sha256(data).hexdigest()=="d2978af080ded91453da75aa25cf3de81927cb3cf1bba2b50a1a50cc122597dc"
old="        let copies := if nid == 0 then 195 else if s.isFbHint then 240"
new="""        -- Truemachinery: give the primary a shorter second pacing interval.
        -- Its input can clear the uplink before a competing reserve broadcast.
        let copies := if nid == 0 then 40 else if s.isFbHint then 240"""
assert data.decode().count(old)==1
result=data.decode().replace(old,new).encode()
src.write_bytes(result)
print(hashlib.sha256(result).hexdigest(),src)
# In the isolated link budget a primary costs 80*(81+71) ns per transfer.
# Six copies and one downlink must clear before the first reserve transfer
# on the shortest nonempty path. This is a reference case, not a bound on
# arbitrary congestion or schedules. Earlier service can change which value wins.
primary = 100500 + 40*500
ordinary = [(199000,66),(180500,102),(178000,113),(183500,87),(186000,74),(185500,82)]
last = primary + 7*80*(81+71)
first = min(start+2*80*(size+71) for start,size in ordinary)
assert last==205620 and first==207440
print("Uncongested primary last delivery offset", last, "earliest competing first", first, "gap", first-last)
