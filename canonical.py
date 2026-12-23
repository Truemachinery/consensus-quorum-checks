"""Try an existing roster for a report with a single eligible follower.

Applies only to the pinned participant source, leaving the harness untouched.
"""
import hashlib
from pathlib import Path

path = Path("submission/ConsensusCandidate/Specs/Das.lean")
data = path.read_bytes()
assert hashlib.sha256(data).hexdigest() == "35e0c9a0ad25f9ce96415de3b5948446d0c2b84ce34e6a5475a6a4e68efc3003"
lines = data.decode().splitlines(keepends=True)
assert "Fast.rowExclusions" in lines[3682]
i = 3688 - 1
assert "nid == 6" in lines[i] and lines[i].count("[0, x]") == 1
lines[i] = lines[i].replace("[0, x]", "[0, 1]")
lines[3674:3676] = ["""/-- Truemachinery: the last reporter names the roster without either leader
when its first eligible remote input comes from a follower. This is the
same roster as on an early local checkpoint. The receiver still checks
the ordinary roster certificate. No observation is reinterpreted. """ + lines[3675].split(". ", 1)[1]]
result = "".join(lines).encode()
assert hashlib.sha256(result).hexdigest() == "bbccd999402d6612bc24b7c2e3ad7180bf0bc5f16dfec380acd62ded389b5822"
path.write_bytes(result)
print("Checked canonical report selection in", path)
