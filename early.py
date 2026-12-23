"""Move two reserve votes to the first validated leader observation."""
import hashlib
from pathlib import Path

path = Path("submission/ConsensusCandidate/Specs/Das.lean")
data = path.read_bytes()
assert hashlib.sha256(data).hexdigest() == "35e0c9a0ad25f9ce96415de3b5948446d0c2b84ce34e6a5475a6a4e68efc3003"
lines = data.decode().splitlines(keepends=True)
assert "Fast.slotPick" in lines[3743]
assert "checkpoint" in lines[3758] and "a == 1" in lines[3758]
lines[3758] = """      else if a == 1 && (nid == 4 || nid == 5 || (nid == 2 && checkpoint)) then some a
"""
lines[3737:3741] = ["""own proposal when 6 leads. Truemachinery: at 4 and 5, back the first
reserve immediately when its validated advertisement leads. This
overlaps the vote with the local checkpoint. Participant 2 still needs
the checkpoint on this path. At 4 a checkpoint can complete a lead by
2 or an ordered prefix of both reserves. Participants 3 and 4
"""]
result = "".join(lines).encode()
path.write_bytes(result)
print(hashlib.sha256(result).hexdigest(), path)
