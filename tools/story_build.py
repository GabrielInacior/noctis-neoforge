"""Builds the story data from tools/story_data.py (and the scenes in tools/dialogue_src/scenes_story_*.py, built by dialogue_build.py).

  python tools/story_build.py            write data/noctis/story/story.json and the noctis.story.* keys (en_us, pt_br)
  python tools/story_build.py --check    fail when a file on disk would change (nothing is written)

Run it after dialogue_build.py and before tools/i18n.py. Do not run it while Gradle or i18n.py writes the language files."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import story_data as D  # noqa: E402
import echo_data as E  # noqa: E402

ROOT = HERE.parent
OUT = ROOT / 'src/main/resources/data/noctis/story/story.json'
LANG = ROOT / 'src/main/resources/assets/noctis/lang'
PREFIX = 'noctis.story.'


def dumps(d, indent=1):
    return json.dumps(d, ensure_ascii=False, indent=indent, sort_keys=True) + '\n'


def compile_story():
    """-> (story.json dict, {key: (en, pt)})"""
    keys = {}
    names = {}
    for slug, tr in D.NAMES.items():
        k = f'{PREFIX}name.{slug}'
        names[slug] = k
        keys[k] = tr
    threads = []
    for t in D.THREADS:
        base = f'{PREFIX}thread.{t["id"]}'
        keys[base + '.title'] = t['title']
        keys[base + '.blurb'] = t['blurb']
        steps = []
        for s in t['steps']:
            keys[f'{base}.{s["id"]}'] = s['text']
            steps.append({'id': s['id'], 'text': f'{base}.{s["id"]}', 'done': s['done'], 'where': D.WHERE[t['id']][s['id']]})
        threads.append({'id': t['id'], 'act': t['act'], 'pact': t['pact'], 'start': t['start'], 'title': base + '.title', 'blurb': base + '.blurb', 'steps': steps})
    sections = []
    for sid, tr in D.SECTIONS:
        k = f'{PREFIX}section.{sid}'
        keys[k] = tr
        sections.append({'id': sid, 'key': k})
    chron = []
    for sec, cid, when, en, pt in D.CHRON:
        k = f'{PREFIX}chron.{cid}'
        keys[k] = (en, pt)
        chron.append({'section': sec, 'id': cid, 'when': when, 'key': k})
    echoes = []
    for flag, (owner, valence, en, pt) in sorted(E.ECHOES.items()):
        k = f'{PREFIX}echo.{flag}'
        keys[k] = (en, pt)
        echoes.append({'flag': flag, 'owner': owner, 'valence': valence, 'key': k})
    for uid, tr in D.UI.items():
        keys[f'{PREFIX}ui.{uid}'] = tr
    return {'echoes': echoes, 'names': names, 'threads': threads, 'sections': sections, 'chronicle': chron}, keys


def main():
    check = '--check' in sys.argv
    story, keys = compile_story()
    changed = []
    text = dumps(story)
    if not OUT.exists() or OUT.read_text(encoding='utf-8') != text:
        changed.append(str(OUT.relative_to(ROOT)))
        if not check:
            OUT.parent.mkdir(parents=True, exist_ok=True)
            OUT.write_text(text, encoding='utf-8', newline='\n')
    for lang, idx in (('en_us', 0), ('pt_br', 1)):
        p = LANG / (lang + '.json')
        d = json.loads(p.read_text(encoding='utf-8'))
        d = {k: v for k, v in d.items() if not k.startswith(PREFIX)}
        for k, t in keys.items():
            d[k] = t[idx]
        out = dumps(d, 2)
        if p.read_text(encoding='utf-8') != out:
            changed.append(str(p.relative_to(ROOT)))
            if not check:
                p.write_text(out, encoding='utf-8', newline='\n')
    print(f'story: {len(D.THREADS)} threads, {sum(len(t["steps"]) for t in D.THREADS)} steps, {len(D.CHRON)} chronicle entries, {len(D.NAMES)} names, {len(keys)} keys (en + pt_br)')
    if check and changed:
        print('would change:', *changed, sep='\n  ')
        sys.exit(1)
    if not check:
        print('wrote', len(changed), 'files')


if __name__ == '__main__':
    main()
