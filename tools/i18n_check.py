"""Translation quality gate for the lang files (complements tools/i18n.py, which only extracts English).

  python tools/i18n_check.py                       check every language, print a table (exit 1 on errors)
  python tools/i18n_check.py --lang pt_br          one language, list every problem
  python tools/i18n_check.py --lang pt_br --candidate part.json
                                                   check a partial {key: text} batch against en_us before merging
  python tools/i18n_check.py --lang pt_br --merge part.json
                                                   check the batch, then merge it into the lang file (canonical format)
  python tools/i18n_check.py --lang pt_br --untranslated [prefix]
                                                   list keys that are still identical to English

Checks (errors unless noted):
  a  the file loads and its keys equal en_us's keys exactly (no extra, none missing); the exception is noctis.guide.*:
     only pt_br must have every key of the Guide, the other languages may omit them (fallback to en_us)
  b  per value: the same format specifiers in the same order (%s %d %1$s, %%), the same section codes (multiset),
     the same number of line breaks, the same leading and trailing spaces; positional specifiers (%1$s)
     are only allowed where the English value already uses them; for pt_br the bullet, middle dot and
     em dash counts must match as well (warning in the other languages)
  c  no mojibake (UTF-8 text that was decoded as Windows-1252 and saved again)
  d  no value identical to English, except proper-name-only strings, strings without letters, and the ALLOW
     list below (pt_br: error; other languages: reported, an error only for keys listed in STRICT_KEYS_SINCE)
  e  translated share (values that differ from English / all keys), printed per language
  w  warning only: short labels that grew by more than 1.3x (UI is narrow)
Reads and writes UTF-8 explicitly. Never edits en_us.json."""
from pathlib import Path
import json,re,sys
root=Path(__file__).resolve().parents[1]
LANG=root/'src/main/resources/assets/noctis/lang'
LANGS=['pt_br','es_es','fr_fr','de_de','it_it','ru_ru','zh_cn','ja_jp']
# The Guide book (tools/guide_build.py) has about 2500 keys of body text. Only pt_br must have all of them; the other
# languages carry the interface strings and the page titles/summaries, and Minecraft falls back to en_us for the rest.
GUIDE_PREFIX='noctis.guide.'
# Dialogue and quest text (tools/dialogue_build.py) is authored in English and Brazilian Portuguese first; the other six languages fall back to en_us for now.
DIALOGUE_PREFIXES=('noctis.dlg.','noctis.quest.','noctis.place.','noctis.prog.','noctis.story.')  # noctis.place.*: tools/place_names.py writes English and pt_br only; noctis.prog.*: prog_data.py; noctis.story.*: tools/story_build.py
# Dialogue lines that are the same in every language: a character answering with a proper name, or Latin.
SAME_DIALOGUE={'noctis.dlg.aldric_pre.start.o1','noctis.dlg.vharn_leave.name.o1','noctis.quest.succession.order.title.1','noctis.dlg.w_hallam_2.start.o1','noctis.dlg.w_hallam_2.start.o2','noctis.dlg.w_hallam_2.start.o3','noctis.story.name.scribe','noctis.story.name.witness_child'}

# Words that are the mod's own proper names (kept untranslated in every language). A value made only of these
# words, digits, section codes, placeholders and punctuation may equal the English value.
PROPER=set('''noctis gehena vesper strigoi lilin draugr frostfang moonhowl bloodmaw thornhide gunwarden gunwardens
arcanum nightblade nightblades bjornheim bjorn sol nyx vharn maren kael aldric bjarnulf hrodulf fenrath lysenne
morrow lupinus sanguinis aurorae'''.split())
# the pack's own names on the signs of the werewolf den (tools/den_tales.py): people, not words
PROPER.update('''aldren anselm aska bran cob dagny dagrun dray edda eirik eyvind fenja ferrow garrick gisla hakon haldane hild ingrun iris ivar jorun josefa karl kolbein lena marit moll njal orm ostrow penn piotr quill runa rurik rusk sand sigrid tomas torvald ulf vane wend wick'''.split())
# Keys whose value may stay identical to English (reason in the comment). Extend with care and explain why.
ALLOW=set()
# 1. coined weapon names and Codex book names: kept in every language (docs/GLOSSARY.md, "Still English by design")
ALLOW.update('noctis.bl.%s.weaponName'%b for b in 'arcanum bjorn bloodmaw dawn draugr frost gunwarden lilin moonhowl nightblade strigoi thornhide vesper'.split())
ALLOW.update('item.noctis.%s'%i for i in ("arcanum_blade bloodmaw_blade dawn_blade draugr_blade frost_blade gunwarden_blade lilin_blade moonhowl_blade "
 "nightblade_blade strigoi_blade thornhide_blade vesper_blade skullsplitter codex_dawn codex_frost codex_vesper samum").split())
# 2. Latin rune and school names, Codex names, names and titles of Sovereigns, Gehena kings and clan guards (game logic matches custom names)
ALLOW.update('noctis.t.%s'%i for i in ("codex_aurorae.4e3b0d5f35 codex_lupinus.f82d3f4730 codex_sanguinis.5456451c52 lupus.591e579e59 magus.f2fdc70baf "
 "sanguis.35de7df975 umbra.c069f5ae08 vitae.1249f46231 countess_maren.0b1225b019 countess_maren_elder_of.8fb7f3ffe7 fenrath_the_feral.a10442034d "
 "grandmaster_aldric.932443da3b hrodulf_alpha_of_frostfang.929a2a7596 hrodulf_the_alpha.146db3c2f6 jarl_bjarnulf_elder_of.3f9cb02cc0 "
 "witchfinder_kael.2d29cc79f5 nyx_shepherd_of_the.2efe78c276 vharn_the_cinder_tyrant.1a4a6620bd jarl.c2bcadea5b karl.b4f8e7de61").split())
# 2b. the names of two dimensions, written the same in pt_br (docs/I18N_GLOSSARY.md: Nether, O Limiar): the Atlas dimension tabs
ALLOW.update('noctis.t.%s'%i for i in ("limiar.b11c581e13 nether.b5ed296386 end.d8f923198e").split())
# 2c. compass letters: North and South are N and S in pt_br too (East is L, West is O)
ALLOW.update(['noctis.ui.atlas.compass.n','noctis.ui.atlas.compass.s','noctis.t.normal.9ff3121d30'])  # Normal reads the same in Portuguese
# 3. words spelled the same in Brazilian Portuguese (or loanwords kept as in vanilla pt_br), Roman-numeral dimension labels
ALLOW.update(['noctis.art.avalanche.name','noctis.art.garrote.name','noctis.art.magnum_opus.name','noctis.art.nosferatu.name',
 'subtitles.noctis.skill.avalanche','subtitles.noctis.skill.garrote','subtitles.noctis.skill.magnum_opus','subtitles.noctis.skill.nosferatu',
 'entity.noctis.wendigo']+['noctis.t.%s'%i for i in ("arcana.5da8b16603 aurora.756bb304f4 berserker.97760b4788 creepers.d059482ccc eclipse.0fb54fc6db "
 "endermen.7c987355a7 frugal.ee4be5bf44 item.52cfa1d198 lunar.b000fa9e8a miasma.c55b027802 mortal.afb5f0f3bc taiga.d5ad1229e8 "
 "ii_nether.d3703509d6 iv_gehena.f607d51772 vi_gehena.6c9c91611f").split()])
# 4. Guide page titles that are boss names (never translated, see 2.) or words spelled the same in Portuguese
ALLOW.update('noctis.guide.%s.title'%i for i in 'aldric bjarnulf fenrath hrodulf kael maren nyx vharn fiend_wendigo crimes'.split())
ALLOW.add('noctis.t.habitat.8b10276278')
# 5. names of the dialogue characters (Dialogue.java), the metre unit of the quest tracker, and "creepers", which is the Portuguese word too
ALLOW.update('noctis.t.'+k for k in '''baba_rada.4959db6d9d jarl_bjarnulf.2d86343aaf aud_winterwort.8326571056 bellamy_crowe.96d753b567 brenna_coldpaw.0ffe6c2229 calliope_rook.69db55a531 cassian_thorne.1c317ee087
cormac_embers.b8f8ce6a05 eirik_honeybeard.a2d14dc382 fenrik.7a236c4846 fenwick_thistledown.7a2633a612 gunnhild_oathsinger.a22ba24dcc hrodulf.7be1db95df hush.ab8d73d813
isaure_quill.7bf93d6202 isidor_vell.2936b6f25f jarl_ragnvald_bearclaw.c4a48f9d88 kethra_ashfall.5fe8f565b0 lady_verbena.874e4ec35f lucan_ravenscar.bd3f602b00
maelis_dusk.c0ed66d6fb ottoline_vane.189457c1a2 sigrun_redmaw.1f7d18d531 thaddeus_mourne.c6d34347be tomas_calloway.df07fe66ba ulf_tally_stick.9749297c0d
ulfgar_frostjaw.694d431259 s_m.11a0754d5b creepers.69d98870a5'''.split())
# Values in these key prefixes are always accepted when identical (loanwords that are the same in Portuguese).
ALLOW_PREFIX=()
# Languages other than pt_br: identical-to-English is only an error for keys listed here (new content).
STRICT_KEYS_SINCE=set()

SPEC=re.compile(r'%(?:(\d+)\$)?([sdf%])')
MOJI=re.compile('[ÂÃâ][\u0080-¿ŒœŠšŸŽžƒˆ˜–-›€™ -ÿ]|�')

def load(l):
    return json.loads((LANG/(l+'.json')).read_text(encoding='utf-8'))
def save(l,d):
    (LANG/(l+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')

def specs(s):
    return [(m.group(1),m.group(2)) for m in SPEC.finditer(s)]
def plain_specs(s):
    return [t for _,t in specs(s)]
def only_names(s):
    """True when the value has no translatable word: numbers, symbols, placeholders, proper names only."""
    t=re.sub('§.','',s);t=SPEC.sub(' ',t)
    words=re.findall(r"[^\W\d_]+",t)
    return all(w.lower() in PROPER or len(w)<=1 for w in words)

def repair(s):
    for _ in range(3):
        if not MOJI.search(s):break
        try:s=s.encode('cp1252').decode('utf-8')
        except Exception:break
    return s

def check_value(k,en,v,l,problems,warns):
    en=repair(en)  # a few en_us values are themselves mojibake; compare against the intended text
    if not isinstance(v,str):problems.append((k,'not a string'));return
    if MOJI.search(v):problems.append((k,'mojibake: %r'%v[:60]))
    # specifiers (literal percent signs: %% pairs are compared as a warning, they are the only thing en_us gets wrong)
    arg_en=[x for x in plain_specs(en) if x!='%'];arg_v=[x for x in plain_specs(v) if x!='%']
    if arg_en!=arg_v:
        problems.append((k,'format specifiers %s vs %s'%(arg_v,arg_en)))
    else:
        if plain_specs(en).count('%')!=plain_specs(v).count('%'):warns.append((k,'literal percent signs %d vs %d'%(plain_specs(v).count('%'),plain_specs(en).count('%'))))
        pe=[x for x in specs(en) if x[0]];pv=[x for x in specs(v) if x[0]]
        if pv and not pe:(problems if l=='pt_br' else warns).append((k,'positional specifier added where English has none'))
        if k.startswith('noctis.place.found.'):pv=[('1',s) if n=='4' else (n,s) for n,s in pv]  # %4$s is the bare proper noun, English only needs %1$s (docs/PLACE_NAMES.md)
        if pe and sorted(pe)!=sorted(pv):problems.append((k,'positional specifiers %s vs %s'%(pv,pe)))
    if sorted(re.findall('§.',en))!=sorted(re.findall('§.',v)):problems.append((k,'section codes %s vs %s'%(sorted(re.findall('§.',v)),sorted(re.findall('§.',en)))))
    if en.count('\n')!=v.count('\n'):problems.append((k,'line breaks %d vs %d'%(v.count('\n'),en.count('\n'))))
    if len(en)-len(en.lstrip(' '))!=len(v)-len(v.lstrip(' ')) or len(en)-len(en.rstrip(' '))!=len(v)-len(v.rstrip(' ')):
        problems.append((k,'leading/trailing spaces differ: %r vs %r'%(v[:12],en[:12])))
    for ch in '•·—':
        if en.count(ch)!=v.count(ch):
            (problems if l=='pt_br' else warns).append((k,'count of %r: %d vs %d'%(ch,v.count(ch),en.count(ch))))
    if v==en and en.strip() and not only_names(en) and k not in ALLOW and k not in SAME_DIALOGUE and not k.startswith(ALLOW_PREFIX):
        if l=='pt_br' or k in STRICT_KEYS_SINCE:problems.append((k,'identical to English'))
    if len(en)<=24 and len(v)>1.3*len(en)+3 and v!=en and not k.startswith(('block.','item.','entity.','subtitles.')):warns.append((k,'long label %d vs %d: %r'%(len(v),len(en),v)))

def run(l,en,d,keys=None,full=True):
    problems=[];warns=[]
    if full:
        for k in en:
            if k not in d and not ((k.startswith(GUIDE_PREFIX) or k.startswith(DIALOGUE_PREFIXES)) and l!='pt_br'):problems.append((k,'missing'))
        for k in d:
            if k not in en:problems.append((k,'not in en_us'))
    for k in (keys if keys is not None else d):
        if k in en and k in d:check_value(k,en[k],d[k],l,problems,warns)
    return problems,warns

def stats(en,d):
    tr=sum(1 for k in en if k in d and d[k]!=en[k])
    same=sum(1 for k in en if k in d and d[k]==en[k] and en[k].strip() and not only_names(en[k]) and k not in ALLOW)
    return tr,same

def arg(name):
    return sys.argv[sys.argv.index(name)+1] if name in sys.argv else None
def main():
    en=load('en_us')
    lang=arg('--lang');cand=arg('--candidate');merge=arg('--merge')
    if '--untranslated' in sys.argv:
        d=load(lang);i=sys.argv.index('--untranslated');pre=sys.argv[i+1] if i+1<len(sys.argv) and not sys.argv[i+1].startswith('--') else ''
        n=0
        for k in en:
            if k.startswith(pre) and (k not in d or d[k]==en[k]) and not only_names(en[k]) and k not in ALLOW:
                print(k,'|',en[k].replace('\n','\\n'));n+=1
        print('%d untranslated'%n);return
    if cand or merge:
        b=json.loads(Path(cand or merge).read_text(encoding='utf-8'))
        problems,warns=run(lang,en,b,full=False)
        problems+= [(k,'not in en_us') for k in b if k not in en]
        for k,m in problems[:400]:print('ERROR',k,'|',m)
        for k,m in warns[:200]:print('warn ',k,'|',m)
        print('%d keys, %d errors, %d warnings'%(len(b),len(problems),len(warns)))
        if merge:
            if problems:print('NOT merged');sys.exit(1)
            d=load(lang);d.update(b);save(lang,d);print('merged into %s.json (%d keys)'%(lang,len(d)))
        elif problems:sys.exit(1)
        return
    bad=0
    print('%-6s %6s %8s %8s %7s %6s %6s'%('lang','keys','differ','same-EN','share','errors','warns'))
    for l in ([lang] if lang else LANGS):
        d=load(l)
        problems,warns=run(l,en,d)
        tr,same=stats(en,d)
        print('%-6s %6d %8d %8d %6.1f%% %6d %6d'%(l,len(d),tr,same,100.0*tr/len(en),len(problems),len(warns)))
        bad+=len(problems)
        if lang:
            for k,m in problems[:500]:print('  ERROR',k,'|',m)
            for k,m in warns[:100]:print('  warn ',k,'|',m)
    if bad:sys.exit(1)
if __name__=='__main__':main()
