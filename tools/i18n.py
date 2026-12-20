"""Internationalisation: extract English text from the Java sources, merge it into en_us.json,
validate every translation and write docs/i18n-report.md.

English in the Java sources is the source of truth. The scanner understands
  T.tr("..")  T.n("..")  TC.s("..")  T.s("..")   -> key noctis.t.<slug>.<hash> (same as T.key)
  T.k("key","..")  TC.k("key","..")              -> the key given in the source
and the table parsers at the bottom (arts, web nodes, ...). New keys are merged into en_us.json;
existing keys written by other generators are never touched. Translations live in the other
lang files (pt_br, es_es, ...); this tool never edits them except with --sort.

  python tools/i18n.py            merge English, validate, write docs/i18n-report.md
  python tools/i18n.py --check    validate only (exit 1 on errors); used by check.py
"""
from pathlib import Path
import json,re,sys
root=Path(__file__).resolve().parents[1]
LANG=root/'src/main/resources/assets/noctis/lang'
SRC=root/'src/main/java/br/noctis'
LANGS=['pt_br','es_es','fr_fr','de_de','ru_ru','zh_cn','ja_jp','it_it']
OWNED=('noctis.t.','noctis.ui.','noctis.art.','noctis.web.','noctis.codex.','noctis.bl.','noctis.power.','noctis.misc.','noctis.alch.')
M64=(1<<64)-1
def fnv(s):
 h=0xcbf29ce484222325
 for b in s.encode('utf8'):h=((h^b)*0x100000001b3)&M64
 return '%016x'%h
def key(en):
 plain=re.sub('§.','',en).lower();slug='';words=0
 for w in re.split('[^a-z0-9]+',plain):
  if not w:continue
  if slug:slug+='_'
  slug+=w;words+=1
  if words>=4 or len(slug)>=24:break
 slug=slug[:28] or 'x'
 return 'noctis.t.'+slug+'.'+fnv(en)[:10]
PH=re.compile(r'%(?:(\d+)\$)?([sd%])')
def has_args(en):return any(m.group(2)!='%' for m in PH.finditer(en))
def lead(en):
 m=re.match('(?:§[0-9a-fk-or])*',en);return m.group(0)
def esc(en):
 b=en[len(lead(en)):]
 return b if has_args(en) else b.replace('%','%%')
def phs(s):return sorted('%'+m.group(2) for m in PH.finditer(s) if m.group(2)!='%')  # %1$s and %s count the same
def codes(s):return sorted(re.findall('§.',s))
UNESC={'n':'\n','t':'\t','"':'"',"\\":"\\","'":"'",'r':'\r'}
def unescape(s):
 s=re.sub(r'\\u([0-9a-fA-F]{4})',lambda m:chr(int(m.group(1),16)),s)
 return re.sub(r'\\(.)',lambda m:UNESC.get(m.group(1),m.group(1)),s)
LIT=r'"(?:[^"\\\n]|\\.)*"'
CONCAT=r'(?:'+LIT+r'(?:\s*\+\s*'+LIT+r')*)'
def lit(s):return unescape(''.join(x[1:-1] for x in re.findall(LIT,s)))
CALLS=[(re.compile(r'\b(?:T\.(?:tr|n|s)|TC\.s)\(\s*('+CONCAT+r')'),False),
       (re.compile(r'\b(?:T\.k|TC\.k)\(\s*('+LIT+r')\s*,\s*('+CONCAT+r')'),True)]
# Screens whose helpers translate their text argument: literals passed to them are extracted too.
SINKS={'Grimoire.java':'center|label|button|paragraph','NoctisJei.java':'text'}
def scan_java():
 out={};where={}
 for f in sorted(SRC.glob('*.java')):
  if f.name in('T.java','TC.java'):continue
  t=f.read_text(encoding='utf8')
  for rx,keyed in CALLS:
   for m in rx.finditer(t):
    if keyed:k=lit(m.group(1));en=lit(m.group(2))
    else:en=lit(m.group(1));k=key(en)
    if k in out and out[k]!=en:raise SystemExit('key collision %s: %r vs %r'%(k,out[k],en))
    out[k]=en;where.setdefault(k,f.name)
  if f.name in SINKS:
   for m in re.finditer(r'\b(?:'+SINKS[f.name]+r')\(\s*g\s*,\s*('+CONCAT+r')\s*[,)]',t):
    en=lit(m.group(1))
    if re.search('[A-Za-z]{2}',re.sub('§.','',en)):out[key(en)]=en;where.setdefault(key(en),f.name)
 return out,where
def tables():
 """Structured English from data tables. Each parser returns {key: english}."""
 out={}
 for p in sorted((root/'tools').glob('i18n_tables_*.py')):
  ns={};exec(compile(p.read_text(encoding='utf8'),str(p),'exec'),ns)
  out.update(ns['extract'](root))
 return out
def load(l):
 p=LANG/(l+'.json')
 return json.loads(p.read_text(encoding='utf8')) if p.exists() else {}
def save(l,d):
 (LANG/(l+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8')
def main():
 check='--check' in sys.argv
 java,where=scan_java()
 src={k:esc(v) for k,v in java.items()}
 src.update({k:esc(v) for k,v in tables().items()})
 en=load('en_us');changed=0
 for k,v in src.items():
  if en.get(k)!=v:en[k]=v;changed+=1
 stale=[k for k in en if (k.startswith('noctis.t.') or (k.startswith('noctis.misc.') and ('.sign.' in k or '.vol.' in k))) and k not in src]    # notices that became pages of books drop out of every language
 if stale and not check:
  for k in stale:del en[k]
  changed+=len(stale)
  for l in LANGS:
   if (LANG/(l+'.json')).exists():
    d=load(l);n=len(d)
    d={k:v for k,v in d.items() if k not in stale}
    if len(d)!=n:save(l,d)
 elif stale:print('i18n: %d stale noctis.t keys (run without --check to prune)'%len(stale))
 if changed and not check:save('en_us',en)
 errors=[];rows=[]
 base=dict(en)
 for k,v in en.items():
  if '%' in v:
   for m in re.finditer(r'%(?!(?:\d+\$)?[sd%])',v.replace('%%','')):
    if k.startswith(OWNED):errors.append('en_us %s: stray %% in %r'%(k,v))
 total=len(en)
 for l in LANGS:
  d=load(l)
  if not (LANG/(l+'.json')).exists():rows.append((l,0,total,total,[]));continue
  same=[];missing=[k for k in en if k not in d]
  for k,v in d.items():
   if k not in en:errors.append('%s: key %s is not in en_us'%(l,k));continue
   if phs(v)!=phs(en[k]):errors.append('%s %s: placeholders %s vs %s'%(l,k,phs(v),phs(en[k])))
   if codes(v)!=codes(en[k]) and en[k].count('§'):errors.append('%s %s: format codes differ'%(l,k))
   if v==en[k] and re.search('[A-Za-z]{4,} [A-Za-z]{3,}',en[k]):same.append(k)
  rows.append((l,len(d)-sum(1 for k in d if k not in en),total,len(missing),same))
 if not check:report(en,rows,where)
 for e in errors[:60]:print('i18n:',e)
 print('i18n: %d keys in en_us (%d new/updated)%s'%(total,changed,'; %d errors'%len(errors) if errors else ''))
 if errors:sys.exit(1)
def report(en,rows,where):
 lines=['# Translation coverage','','Generated by `python tools/i18n.py`. English (`en_us.json`) is the source of truth; Minecraft falls back to it for any key a language lacks.','',
  '| Language | Translated | Missing | Identical to English (multi-word) |','|---|---|---|---|']
 for l,have,total,miss,same in rows:lines.append('| %s | %d / %d (%d%%) | %d | %d |'%(l,have,total,100*have//max(1,total),miss,len(same)))
 lines+=['','Groups of keys in en_us.json:','']
 g={}
 for k in en:
  p='.'.join(k.split('.')[:2]) if k.split('.')[0] in('noctis','block','item','entity','subtitles') else k.split('.')[0]
  g[p]=g.get(p,0)+1
 for p,n in sorted(g.items(),key=lambda x:-x[1]):lines.append('- `%s`: %d'%(p,n))
 (root/'docs/i18n-report.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
if __name__=='__main__':main()
