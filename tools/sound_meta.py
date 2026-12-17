"""Scan the Java sources once and write tools/sound_meta.json, the creature and spell table the sound
generators design from. Rendering never reads Java (another job may be editing it); it reads this file.

    python tools/sound_meta.py            rewrite tools/sound_meta.json
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
J = ROOT / 'src/main/java/br/noctis'


def read(n): return (J / n).read_text(encoding='utf8')


def main():
    meta = {}
    # ---- fiends: id, display name, health, attack, speed, scale, flies, colour, trick, habitat
    fam = {}
    for names, f in re.findall(r'case ([^;]+?) -> "([a-z]+)";', read('Voices.java')):
        for who in re.findall(r'"([a-z_]+)"', names): fam[who] = f
    fiends = []
    for m in re.finditer(r'new Kind\("([a-z_0-9]+)", "([^"]+)", "fiend_[a-z_0-9]+", (\d+), (\d+), ([\d.]+), ([\d.]+), (true|false), 0x(\w+), Trick\.(\w+), "([^"]*)"\)', read('Fiends.java')):
        i, name, hp, atk, spd, sc, fl, col, trick, hab = m.groups()
        fiends.append(dict(id=i, name=name, hp=int(hp), atk=int(atk), speed=float(spd), scale=float(sc), flies=fl == 'true',
                           color=col, trick=trick, habitat=hab, family=fam.get(i, 'growl')))
    meta['fiends'] = fiends
    # ---- lords (Dread), sovereigns, sentries
    lords = []
    for i, m in enumerate(re.finditer(r'new Kind\(T\.n\("([^"]+)"\), "boss_(\w+)", (\d+), (\d+), ([\d.]+), ([\d.]+), (true|false), 0x(\w+)', read('Dread.java'))):
        lords.append(dict(index=i, name=m[1], key=m[2], hp=int(m[3]), scale=float(m[6]), flies=m[7] == 'true', color=m[8]))
    meta['lords'] = lords
    # ---- spells: pact line, tradition, shape and flags
    spells = []
    L = 0; group = ''; color = 'c0182f'
    for line in read('Spellcraft.java').splitlines():
        s = line.strip()
        mg = re.match(r'//\s*([A-Za-z\' -]+):\s*(.*)\.?$', s)
        if mg: group = mg[1] + ': ' + mg[2]
        ml = re.match(r'(?:int )?L = (\d+)[,;] ?C = 0x(\w+);', s)
        if ml: L = int(ml[1]); color = ml[2]
        m = re.match(r's\(L, "([^"]+)", "([^"]+)", T\.n\("([^"]+)"\), Shape\.(\w+),(.*?), C, "([^"]*)", "([^"]*)", "([^"]*)", "([^"]*)", "([^"]*)", "((?:[^"\\]|\\.)*)"\);', s)
        if m:
            nums = [x.strip() for x in m[5].split(',')]
            spells.append(dict(id=m[1], name=m[2], school=m[3], shape=m[4], line=L, group=group, color=color, nums=nums,
                               base=m[6], effects=m[7], self=m[8], summon=m[9], tags=m[10], desc=m[11]))
    meta['spells'] = spells
    arts = []
    for m in re.finditer(r'\ba\((\d), "([^"]+)", "([^"]+)", Kind\.(\w+), (\d+), (\d+), (\d+), "((?:[^"\\]|\\.)*)"\);', read('Arts.java')):
        arts.append(dict(id=m[2], name=m[3], pact=int(m[1]), kind=m[4], level=int(m[5]), cost=int(m[6]), cd=int(m[7]), desc=m[8]))
    meta['arts'] = arts
    sigs = []
    for m in re.finditer(r'new Line\("(\w+)", "([^"]+)", "([^"]+)", 0x(\w+), "(\w+)", "([^"]+)", "([^"]+)"', read('Bloodline.java')):
        sigs.append(dict(key=m[1], house=m[2], motto=m[3], color=m[4], weapon=m[5], weapon_name=m[6], signature=m[7]))
    meta['signatures'] = sigs
    pw = read('Powers.java').split('NAMES =')[1].split('};')[0]
    meta['innate'] = [re.findall(r'T\.n\("([^"]+)"\)', row) for row in re.findall(r'\{([^{}]*)\}', pw)]
    Path(ROOT / 'tools/sound_meta.json').write_text(json.dumps(meta, indent=1, ensure_ascii=False) + '\n', encoding='utf8')
    print({k: len(v) for k, v in meta.items()})


if __name__ == '__main__':
    main()
