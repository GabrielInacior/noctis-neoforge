import sys
if '--legacy' not in sys.argv:
    sys.exit('oath_audio.py is superseded by tools/sounds.py (snd_voices, snd_spells) and would overwrite the new voices and spell sounds. '
             'Pass --legacy only if you really want the old 22 kHz set back.')
from pathlib import Path
import re, json, zlib
import numpy as np
import soundfile as sf
from scipy.signal import butter,sosfilt
R=22050
J=Path('src/main/java/br/noctis')
A=Path('src/main/resources/assets/noctis')
D=Path('src/main/resources/data/noctis')
def read(p):return p.read_text(encoding='utf8')
def dump(p,data):p.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
events=json.loads(read(A/'sounds.json'))
lang=json.loads(read(A/'lang/en_us.json'))
ids=[]
def rng(key):return np.random.default_rng(zlib.crc32(key.encode()))
def noise(g,t,lo,hi):
    v=sosfilt(butter(2,[lo,hi],btype='band',fs=R,output='sos'),g.normal(size=len(t)))
    return v/v.std()
def wave(f):return np.sin(2*np.pi*np.cumsum(f)/R)
def write(key,title,v,level=.68,loop=False):
    assert key not in ids
    ids.append(key)
    path=key.replace('.','/')
    p=A/'sounds'/(path+'.ogg')
    p.parent.mkdir(exist_ok=True,parents=True)
    if not loop:
        v*=np.minimum(1,np.arange(len(v))/90)*np.minimum(1,np.arange(len(v))[::-1]/900)
        for dt,amp in [(0.047,.18),(.093,.11),(.151,.06)]:
            n=int(R*dt)
            v[n:]+=v[:-n]*amp
        v[-600:]*=np.linspace(1,0,600)
    v=np.tanh(v/(v.std()*4))*level
    sf.write(p,v,R,format='OGG',subtype='VORBIS')
    subtitle='subtitles.noctis.'+key
    events[key]={'subtitle':subtitle,'sounds':['noctis:'+path]}
    lang[subtitle]=title
def voice(key,title,family,action,boss=False):
    g=rng(key);body=rng(key.rsplit('.',1)[0])
    pitch,wind={'moan':(117,430),'growl':(79,650),'rattle':(180,3300),'hiss':(149,4900),'wail':(320,1300),'screech':(410,2550)}[family]
    pitch*=body.uniform(.76,1.38)*(.71 if boss else 1)
    dur,attack,fall={'hurt':(.34,1.5,.74),'death':(1.29,1.26,.31),'ambient':(.91,.92,.84),'spawn':(2.2,.62,1.18),'warning':(.91,1.1,1.73)}[action]
    t=np.arange(int(R*dur*g.uniform(.86,1.16)))/R
    u=t/t[-1]
    breath=noise(g,t,wind*.27,wind)
    pulse=body.uniform(3,8)
    hz=pitch*(attack+(fall-attack)*u+.16*np.sin(u*np.pi*body.integers(2,6))+.042*np.sin(6.28*t*pulse))
    phase=2*np.pi*np.cumsum(hz*(1+.032*breath))/R
    voice=sum(np.sin(n*phase)*n**(-.82) for n in range(1,8))
    grit=.5+.5*np.sin(6.28*t*body.uniform(16,37))
    if family=='growl':voice=(voice+.67*breath)*(.34+grit)
    if family=='moan':voice+=.4*np.sin(phase*.508)+.18*breath
    if family=='rattle':voice=(.35*voice+breath+np.sin(phase*6))*grit**6
    if family=='wail':voice=np.sin(phase)+.49*np.sin(phase*1.017)+.12*breath
    if family=='hiss':voice=.22*voice+breath*(.7+.3*grit)
    if family=='screech':voice=.55*voice+.5*np.sin(phase*2.31)+.37*breath
    if boss:voice+=.75*wave(56+21*np.sin(u*3))+.47*np.sin(phase*.667)
    v=voice*(1-np.exp(-t*(105 if action=='hurt' else 16)))*(1-u)**.66*(.76+.24*np.sin(t*6.28*pulse))
    if action=='warning':v+=np.sin(phase*2)*(.5+.5*np.cos(t*18))**3
    write(key,title+' '+dict(ambient='calls',death='falls',hurt='recoils',spawn='awakens',warning='prepares an attack')[action],v,.44 if action=='ambient' else .71)
families={}
for names,fam in re.findall(r'case ([^;]+?) -> "([a-z]+)";',read(J/'Voices.java')):
    for who in re.findall('"([a-z_]+)"',names):families[who]=fam
def calls(key,title,fam,boss=False):
    for action in (['ambient','hurt','death','warning','spawn'] if boss else ['ambient','hurt','death']):
        voice(key+'.'+action,title,fam,action,boss)
for who,name in re.findall(r'new Kind\("([a-z_0-9]+)", "([^"]+)"',read(J/'Fiends.java')):
    calls('voice.'+who,name,families.get(who,'growl'))
bosses=re.findall(r'new Kind\("([^"]+)", "boss_',read(J/'Dread.java'))
for i,name in enumerate(bosses):
    calls('lord.'+str(i),name,['wail','hiss','growl','rattle','moan','growl','rattle','growl','wail'][i],True)
for n,name in enumerate(['Lysenne','Skoll','Morrow','Ilyra','Vael','Sareth']):
    calls('sovereign.'+str(n+1),name,['wail','growl','rattle','hiss','moan','screech'][n],True)
for i,pact in enumerate(['Vesper','Frostfang','Dawn']):
    for j,role in enumerate(['Vanguard','Ember Shot','Hexweaver']):
        calls(f'sentry.{i+1}.{j}',pact+' '+role,['growl','hiss','wail'][j])
def magic(key,name,shape):
    g=rng(key)
    rise=shape in ('BUFF','FORM','HEAL','SUMMON','WARD','GATE','CROWN')
    fast=shape in ('DASH','TARGET','LINE','BEAM','SHOT')
    t=np.arange(int(R*g.uniform(.59,.92)*(1.55 if rise else 1)))/R
    u=t/t[-1]
    pitch=110*2**(g.integers(-5,19)/12)
    slope=1.2 if rise else -.72
    f=pitch*(1.1+slope*u+.25*np.sin(3*u)+.7*np.exp(-35*t))
    blast=noise(g,t,180,g.uniform(1150,6100))
    v=.72*wave(f)+.5*wave(f*.5)+.31*wave(f*g.choice([1.5,2.01,2.66,3.1]))
    v*=np.exp(-u*(2 if rise else 5))
    v+=blast*(.35 if rise else .72)*np.exp(-u*9)
    if fast:v+=blast*np.sin(np.pi*u)**6*.42
    if not rise:v+=wave(48+130*np.exp(-22*t))*np.exp(-8*t)
    for j in range(2 if fast else 5):
        x=t-.07-j*g.uniform(.041,.083)
        note=pitch*2**(g.choice([0,3,5,7,10,12,15,19])/12)
        v+=.28*np.sin(12.566*note*x)*np.exp(-np.abs(x)*9)*(x>0)
    write(key,name,v,.64)
for id,name,shape in re.findall(r's\(L, "([^"]+)", "([^"]+)", "[^"]+", Shape\.(\w+)',read(J/'Spellcraft.java')):
    magic('skill.'+id,name,shape)
for id,name,shape in re.findall(r'a\(\d, "([^"]+)", "([^"]+)", Kind\.(\w+)',read(J/'Arts.java')):
    magic('skill.'+id,name,shape)
for i,row in enumerate(re.findall(r'\{"([^{}]+)"\}',read(J/'Powers.java').split('NAMES =')[1].split('};')[0])):
    for j,name in enumerate(row.split('", "')):magic(f'innate.{i+1}.{j}',name,['WAVE','DASH','ZONE','WARD','BURST'][j])
for i,name in enumerate(re.findall(r'new Line\(.*?, "[^"]+", "[^"]+", 0x\w+, "[^"]+", "[^"]+", "([^"]+)"',read(J/'Bloodline.java'))):
    magic('signature.'+str(i),name,'TARGET')
for i,name in enumerate(['Nightwing','Direwolf','Dawnwarden']):magic('change.'+str(i+1),name,'FORM')
t=np.arange(R*12//10)/R
v=noise(rng('feed'),t,170,800)*.15
for start in [.06,.24,.57,.73,.95]:
    x=t-start
    v+=np.sin(6.283*(105*x-143*x*x))*np.exp(-np.abs(x)*21)
write('vampire.feed','Vampire feeds',v,.51)
regions=set(re.findall('"biome": "noctis:(.*?)"',read(D/'dimension/gehena.json')))
for id in sorted(regions):
    g=rng(id)
    t=np.arange(R*19)/R
    f=g.uniform(44,98)
    wet=id in ['sanguine_sea','mirror_lakes','vein_caverns','ember_fen']
    ice=id in ['glacier_of_sorrow','frozen_catacombs','ivory_wastes']
    hot=id in ['ember_fen','obsidian_spires','salt_of_ashes']
    v=noise(g,t,70,470 if wet else 1180)*(.15+.06*np.sin(t*g.uniform(.5,2)))
    v+=.15*wave(f+1.8*np.cos(t))+.11*wave(f*1.5+.55*np.sin(t*.7))
    if hot:v+=noise(g,t,800,5100)*(.075+.025*np.sin(t*5))**2*9
    for j in range(31 if wet else 9):
        x=t-g.uniform(0,19)
        note=f*g.choice([2,3,4,6,8])*(2.3 if ice else 1)
        v+=.23*np.sin(6.28*note*x*(1+(.43 if wet else .004)*x))*np.exp(-np.abs(x)*(14 if wet else g.uniform(1,5)))
    if id in ('flesh_maw','vein_caverns','charnel_fields'):
        v+=.4*np.sin(t*379)*np.maximum(0,np.sin(5*t))**9
    v[:R]=v[:R]*t[:R]+v[-R:]*(1-t[:R])
    write('region.'+id,id.replace('_',' ').title()+' ambience',v[:-R],.23,True)
    file=D/'worldgen/biome'/(id+'.json')
    data=json.loads(read(file))
    data['attributes']['minecraft:audio/ambient_sounds']['loop']='noctis:region.'+id
    dump(file,data)
from collections import Counter
counts=Counter(k.split('.')[0] for k in ids)
print(counts)
assert counts['skill']==180 and counts['voice']==201 and counts['signature']==12 and counts['innate']==15 and counts['lord']==45
dump(A/'sounds.json',events)
dump(A/'lang/en_us.json',lang)
(J/'SoundSet.java').write_text('package br.noctis;\n\n// Generated by tools/oath_audio.py\nfinal class SoundSet {\n  static final String[] IDS = {\n'+''.join('    "'+k+'",\n' for k in ids)+'  };\n}\n',encoding='utf8')
