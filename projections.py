"""Compare evidence at the last reporter without merging any codes."""
from collections import Counter
from quorums import read, check, ok

table = read()
assert len(table) == 420
classes = Counter()
for row in table:
    old = row.vec[6]
    if old not in {"R02", "R03", "R04", "R05"}:
        continue
    replacement = row.sub(6, old, "R01")
    assert check(replacement)
    if replacement in table:
        result = "already present"
    elif all(ok(replacement, entry) for entry in table):
        result = "pairwise compatible with existing entries"
    else:
        result = "conflict with an existing entry"
    classes[row.mark, result] += 1
    if not row.mark:
        assert replacement in table
for (marked, label), count in sorted(classes.items()):
    print("requires primary mark", marked, label, count)
assert classes == {
    (False, "already present"): 16,
    (True, "pairwise compatible with existing entries"): 35,
    (True, "conflict with an existing entry"): 62,
}
# The implementation only chooses one existing roster to report.
# It never rewrites a received message or inserts rules into the table.
