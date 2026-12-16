#!/bin/bash
# Rebuild one or more single structures from their generators and re-run every post pass that touches them, in generate.py's order.
#   bash tools/rebuild_single.sh blood_cathedral [ember_bastion ...]
cd "$(dirname "$0")/.."
for id in "$@"; do
  python tools/structures.py $id 2>&1 | grep -E "INVALID|Traceback|Error|size=" | cut -c1-160
  python tools/gore_dressing.py $id | tail -1
  python tools/redress.py $id | tail -1
  python tools/roof_dressing.py $id | tail -1
  python tools/castle_dress.py $id | tail -1
done
python tools/spacing.py | tail -1
