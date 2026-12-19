"""scratch: append a family to the round eleven CHANGELOG and TESTING entries, write the gallery sheet, ledger rows and stage files.
usage: _t11_commit.py KEY "changelog bullet" "testing sentence" "ledger note" names... -- gallery_out rowspec..."""
import sys, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
key, cl, te, note = sys.argv[1:5]
rest = sys.argv[5:]
i = rest.index("--")
names, gal = rest[:i], rest[i + 1:]
s = (ROOT / "CHANGELOG.md").read_text(encoding="utf8")
marker = "\n## Realms: the Limiar"
s = s.replace(marker, cl + "\n" + marker, 1) if False else s
# insert the bullet after the last bullet of the round eleven section: before the blank line preceding the next '## '
a = s.index("## Texture round eleven")
b = s.index("\n## ", a + 5)
s = s[:b].rstrip("\n") + "\n" + cl + "\n" + s[b:]
(ROOT / "CHANGELOG.md").write_text(s, encoding="utf8")
t = (ROOT / "docs/TESTING.md").read_text(encoding="utf8")
a = t.index("## Texture round eleven")
b = t.index("\n## ", a + 5)
t = t[:b].rstrip("\n") + "\n\n" + te + "\n" + t[b:]
(ROOT / "docs/TESTING.md").write_text(t, encoding="utf8")
subprocess.run([sys.executable, str(ROOT / "tools/tex9_ledger.py"), "item", "OK", note] + names, check=True)
