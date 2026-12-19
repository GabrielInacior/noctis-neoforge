"""scratch review: python tools/_t11_sheet.py SCRATCHDIR out.png names... (names from scratch dir, then 'v:' refs after --)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex11_lib as T, sheet10 as S
from PIL import Image
d = Path(sys.argv[1]); out = sys.argv[2]
orig = S.load
def load(ref):
    if ref.startswith("x:"):
        return Image.open(d / (ref[2:] + ".png")).convert("RGBA")
    return orig(ref)
S.load = load
rows = []
for a in sys.argv[3:]:
    lab, _, refs = a.partition("=")
    rows.append((lab, refs.split(",")))
T.sheet(rows, out, sc=8)
