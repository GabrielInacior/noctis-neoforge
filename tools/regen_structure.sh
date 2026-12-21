#!/usr/bin/env bash
# Regenerate one or more dungeon-class structures with the full post chain (docs/INTERIORS_STRUCTURES.md, thirteenth batch).
#   bash tools/regen_structure.sh crimson_castle [plague_asylum ...]
# Order: generator (shell + rooms), chandeliers, lints and repairs, then the passes that rewrite structure JSON (spacing, realms, grounding, waterproof), then the checks.
set -e
cd "$(dirname "$0")/.."
for id in "$@"; do
  python tools/dungeons.py "$id" --no-gallery
  python tools/chandelier_dressing.py "$id"
  python tools/prop_lint.py --fix "$id"
  python tools/support_lint.py --fix "$id"
  python tools/prop_lint.py --fix "$id"
  python tools/solid_repair.py "$id"
  python tools/structure_repair.py "$id"
done
python tools/spacing.py
python tools/realms.py
python tools/grounding.py > /dev/null
python tools/waterproof.py
for id in "$@"; do if [ -f "tools/book_texts/$id.txt" ]; then python tools/book_pass.py "$id"; fi; done   # phase 7: labels on the walls, the notices as volumes on lecterns (structures with a profile)
for id in "$@"; do if [ -f "tools/book_texts/$id.txt" ]; then python tools/book_loot.py "$id"; fi; done   # phase 7C: loot books wrapped, chiseled shelves (idempotent)
python tools/coherence_fix.py "$@"   # turn or take away what cannot work: lecterns and chairs facing walls, racks with air behind, signs and banners on nothing (tools/coherence_lint.py)
python tools/audit_patch.py > /dev/null   # phase 9: the few audit findings that no generator owns (a barrel before a door, a bookcase before a ladder); idempotent
for id in "$@"; do
  python tools/structure_lint.py "$id" | tail -12
  python tools/audit_structures.py "$id" | tail -8
done
python tools/check_dungeons.py | tail -5
python tools/grounding.py --check > /dev/null || { python tools/grounding.py --check | tail -3; exit 1; }   # phase 10: fails when a settlement JSON went back to a vanilla beard (tools/towns.py now writes the grounded form itself)
python tools/waterproof.py --check > /dev/null || { python tools/waterproof.py --check | tail -3; exit 1; }
