"""i18n table parsers: structured English text kept in Java data tables.
Each key is noctis.<group>.<id>.<field>; the Java side builds the same key with T.k / TC.k."""
import re
LIT=r'"((?:[^"\\\n]|\\.)*)"'
def un(s):
 s=re.sub(r'\\u([0-9a-fA-F]{4})',lambda m:chr(int(m.group(1),16)),s)
 return re.sub(r'\\(.)',lambda m:{'n':'\n','t':'\t'}.get(m.group(1),m.group(1)),s)
def extract(root):
 out={};src=root/'src/main/java/br/noctis'
 t=(src/'Arts.java').read_text(encoding='utf8')
 for m in re.finditer(r'\ba\(\d+,\s*'+LIT+r',\s*'+LIT+r',\s*Kind\.\w+,[^"]*?,\s*'+LIT+r'\);',t):
  out['noctis.art.%s.name'%m.group(1)]=un(m.group(2));out['noctis.art.%s.info'%m.group(1)]=un(m.group(3))
 t=(src/'Spellcraft.java').read_text(encoding='utf8')
 for m in re.finditer(r'^\s*s\(L,\s*'+LIT+r',\s*'+LIT+r',\s*(?:T\.n\()?'+LIT+r'\)?,[^\n]*?,\s*'+LIT+r'\);',t,re.M):
  out['noctis.art.%s.name'%m.group(1)]=un(m.group(2));out['noctis.art.%s.info'%m.group(1)]=un(m.group(4))
 t=(src/'Bloodline.java').read_text(encoding='utf8')
 for m in re.finditer(r'new Line\('+LIT+r',\s*'+LIT+r',\s*'+LIT+r',\s*0x[0-9a-f]+,\s*'+LIT+r',\s*'+LIT+r',\s*'+LIT+r',\s*'+LIT+r',\s*'+LIT+r',\s*'+LIT+r',\s*'+LIT+r'\)',t,re.S):
  g=[un(x) for x in m.groups()]
  for f,v in zip(['name','motto','weapon','weaponName','art','artInfo','passive','bonus','home'],g[1:]):
   if f!='weapon':out['noctis.bl.%s.%s'%(g[0],f)]=v
 t=(src/'Alchemy.java').read_text(encoding='utf8')
 for m in re.finditer(r'^\s*r\(Station\.\w+,\s*'+LIT+r',\s*\d+,\s*'+LIT,t,re.M):
  out['noctis.alch.'+m.group(1)]=un(m.group(2))
 return out
