"""Builds the dialogue data from tools/dialogue_src. See docs/DIALOGUE.md.

  python tools/dialogue_build.py            validate, write data/noctis/dialogue/*.json and the noctis.dlg.* keys
  python tools/dialogue_build.py --check    validate and fail when a file on disk would change (nothing is written)

Inputs : tools/dialogue_src/tones.py (rule-built lines) and tools/dialogue_src/scenes_*.py (hand-written scenes)
Outputs: src/main/resources/data/noctis/dialogue/{index.json,tones.json,<script>.json}
         noctis.dlg.* keys in en_us.json and pt_br.json (the other six languages fall back to English for now)
Do not run it while a Gradle task or tools/i18n.py is writing the language files."""
import importlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'dialogue_src'))
import dialogue_lib as L  # noqa: E402
import names_pt  # noqa: E402

QUEST_TEXT_KEY = re.compile(r'^noctis\.quest\.[a-z_]+\.[a-z_0-9]+\.(?:%s)\.\d+$' % '|'.join(L.QUEST_PARTS))


def dumps(d, indent=2):
    return json.dumps(d, ensure_ascii=False, indent=indent, sort_keys=True) + '\n'


def owned(key):
    """Keys this build writes, and so may drop when a source disappears. The quest engine has noctis.quest.* keys of its own."""
    return key.startswith('noctis.dlg.') or bool(QUEST_TEXT_KEY.match(key))


def load_sources():
    scripts = []
    for f in sorted((HERE / 'dialogue_src').glob('scenes_*.py')):
        scripts += importlib.import_module(f.stem).SCENES
    tones = {}
    for f in sorted((HERE / 'dialogue_src').glob('tones*.py')):
        for k, d in importlib.import_module(f.stem).TONES.items():
            tones.setdefault(k, {}).update({t: [L.T(v) for v in vs] for t, vs in d.items()})
    quests = {}
    for f in sorted((HERE / 'dialogue_src').glob('quests_*.py')):
        for fam, d in importlib.import_module(f.stem).QUESTS.items():
            for tone, parts in d.items():
                quests.setdefault(fam, {}).setdefault(tone, {}).update({p: [L.T(v) for v in vs] for p, vs in parts.items()})
    return scripts, tones, quests


def main():
    check = '--check' in sys.argv
    scripts, tones, quests = load_sources()
    errs = L.validate(scripts) + L.check_tones(tones) + L.check_quests(quests)
    if errs:
        print('\n'.join(errs))
        print(len(errs), 'errors')
        sys.exit(1)
    files, keys = {}, {}
    for s in scripts:
        j, k = L.compile_script(s)
        files[s['id'] + '.json'] = dumps(j, 1)
        keys.update(k)
    tj, tk = L.compile_tones(tones)
    files['tones.json'] = dumps(tj, 1)
    keys.update(tk)
    qj, qk = L.compile_quests(quests)
    files['quest_text.json'] = dumps(qj, 1)
    keys.update(qk)
    files['index.json'] = dumps({'scripts': sorted(s['id'] for s in scripts), 'tones': sorted(tones), 'questFamilies': sorted(quests)}, 1)
    langs = {}
    for lang, idx in (('en_us', 0), ('pt_br', 1)):
        p = L.LANG / (lang + '.json')
        d = json.loads(p.read_text(encoding='utf-8'))
        d = {k: v for k, v in d.items() if not owned(k)}
        for k, t in keys.items():
            d[k] = names_pt.apply(t[idx]) if idx else t[idx]
        langs[p] = dumps(d)
    changed = []
    L.OUT.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        p = L.OUT / name
        if not p.exists() or p.read_text(encoding='utf-8') != text:
            changed.append(str(p.relative_to(L.ROOT)))
            if not check:
                p.write_text(text, encoding='utf-8', newline='\n')
    for p, text in langs.items():
        if not p.exists() or p.read_text(encoding='utf-8') != text:
            changed.append(str(p.relative_to(L.ROOT)))
            if not check:
                p.write_text(text, encoding='utf-8', newline='\n')
    # stale script files that no source produces any more
    for p in L.OUT.glob('*.json'):
        if p.name not in files:
            changed.append(str(p.relative_to(L.ROOT)) + ' (stale)')
            if not check:
                p.unlink()
    n_lines = len(keys)
    print(f'dialogue: {len(scripts)} scripts, {sum(len(s["nodes"]) for s in scripts)} nodes, {len(tones)} tones, {len(quests)} quest families, {n_lines} text keys (en + pt_br)')
    if check and changed:
        print('would change:', *changed, sep='\n  ')
        sys.exit(1)
    if not check:
        print('wrote', len(changed), 'files')


if __name__ == '__main__':
    main()
