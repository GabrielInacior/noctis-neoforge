"""Brazilian Portuguese for the Atlas (docs/ATLAS.md): the map, the compass, the waypoints and the filters.

English in the Java sources is the source of truth (tools/i18n.py merges it into en_us.json). This tool writes the pt_br lines of the
Atlas into pt_br.json: it looks up every English text below, computes the same key the game computes and sets the line. Safe to run again
(it only sets the keys it owns) and `python tools/i18n_check.py` validates the result (placeholders, section signs, length).

  python tools/atlas_pt.py
"""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
import i18n
from atlas_pt_data import PT_OLD
LANG=root/'src/main/resources/assets/noctis/lang'

PT={
'Drag: turn   Right-drag: move   Wheel: zoom   Click: waypoint   Right-click: menu   B: waypoint here   T: top   F: flat   H: all keys':'Arrastar: girar   Botão direito: mover   Roda: zoom   Clique: ponto   Clique direito: menu   B: ponto aqui   T: de cima   F: plano   H: todas as teclas',
'Drag: turn   Wheel: zoom   Click: waypoint   H: all keys':'Arrastar: girar   Roda: zoom   Clique: ponto   H: todas as teclas',
'H: all keys':'H: teclas',
'Show all the keys (H)':'Mostrar todas as teclas (H)',
'H or F1: all the keys, Shift+H: show or hide the hints bar':'H ou F1: todas as teclas, Shift+H: mostrar ou ocultar a barra de dicas',
'Keys':'Teclas',
'Buttons':'Botões',
'Relief or flat map (F)':'Relevo ou mapa plano (F)',
'A Nemesis, last seen here (the ring grows as the sighting ages)':'Um Nêmesis, visto por último aqui (o anel cresce com a idade do avistamento)',
'A place a quest sends you to':'Um lugar para onde uma missão manda você',
'A place is drawn in the colour of the house that held it when you saw it. The throne of an Elder takes the Elder\'s own colour. Ground you have not seen is dark.':'Um lugar é desenhado na cor da casa que o tinha quando você o viu. O trono de um Ancião leva a cor do próprio Ancião. O chão que você não viu fica escuro.',
'An area to search or clear':'Uma área para vasculhar ou limpar',
'Camp or caravan':'Acampamento ou caravana',
'Cancel':'Cancelar',
'Castle or stronghold':'Castelo ou fortaleza',
'Centre on you (R)':'Centralizar em você (R)',
'Centre the map here':'Centralizar o mapa aqui',
'Click for more':'Clique para mais opções',
'Click the map to place a waypoint, or press B to mark where you stand.':'Clique no mapa para criar um ponto de referência, ou aperte B para marcar onde você está.',
'Click to centre the map on it, right-click for more':'Clique para centralizar o mapa nele, clique direito para mais opções',
'Colour':'Cor',
'Copied: %s':'Copiado: %s',
'Copy the coordinates':'Copiar as coordenadas',
'Crypt or necropolis':'Cripta ou necrópole',
'Delete':'Apagar',
'Controls':'Controles',
'Drag: turn and tilt the map':'Arrastar: girar e inclinar o mapa',
'Right-drag or arrows: move the map':'Botão direito ou setas: mover o mapa',
'Wheel, + and -: zoom':'Roda, + e -: zoom',
'Click the map: new waypoint':'Clicar no mapa: novo ponto',
'Right-click: menu':'Clique direito: menu',
'B: waypoint where you stand':'B: ponto onde você está',
'T: top view, F: flat map':'T: vista de cima, F: mapa plano',
'R: centre on you, A and D: turn':'R: centralizar em você, A e D: girar',
'1 to 5: choose the world':'1 a 5: escolher o mundo',
'/: search, Esc: clear it':'/: buscar, Esc: limpar a busca',
'Q, G, W, L: the panels, Tab: hide the panel':'Q, G, W, L: os painéis, Tab: ocultar o painel',
'Dungeon, mine or forge':'Masmorra, mina ou forja',
'Dungeons and crypts':'Masmorras e criptas',
'Edit waypoint':'Editar ponto de referência',
'End':'End',
'Every quest, not only the followed':'Todas as missões, não só as seguidas',
'Filters':'Filtros',
'Filters (G)':'Filtros (G)',
'Flat map: switch to the relief (F)':'Mapa plano: trocar para o relevo (F)',
'Fog':'Névoa',
'Follow this quest':'Seguir esta missão',
'Followed':'Seguida',
'Followed: %s of %s':'Seguidas: %s de %s',
'Gate or portal':'Portão ou portal',
'Grid':'Grade',
'Ground':'Terreno',
'Hall':'Salão',
'Hidden':'Oculto',
'Hide':'Ocultar',
'Hide on the map and the compass':'Ocultar no mapa e na bússola',
'Hunter realms':'Reinos de caçadores',
'Icon':'Ícone',
'Layers':'Camadas',
'Legend':'Legenda',
'Legend (L)':'Legenda (L)',
'Markers':'Marcas',
'Name':'Nome',
'Names':'Nomes',
'Nemeses':'Nêmesis',
'New waypoint':'Novo ponto de referência',
'New waypoint at the view centre':'Novo ponto no centro da vista',
'Not followed':'Não seguida',
'Only markers on explored ground':'Só marcas em terreno explorado',
'Other places':'Outros lugares',
'Place':'Criar',
'Place a waypoint here':'Criar um ponto de referência aqui',
'Places':'Lugares',
'Quests':'Missões',
'Quests and people':'Missões e pessoas',
'Quests (Q)':'Missões (Q)',
'Relief: switch to the flat map (F)':'Relevo: trocar para o mapa plano (F)',
'Restore the defaults':'Restaurar o padrão',
'Ruins and shrines':'Ruínas e santuários',
'%s of %s waypoints':'%s de %s pontos de referência',
'Save':'Salvar',
'Search':'Buscar',
'Search places and quests':'Buscar lugares e missões',
'Search places, quests and waypoints (/)':'Buscar lugares, missões e pontos de referência (/)',
'Seat of an Elder or a lair':'Trono de um Ancião ou covil',
'Show':'Mostrar',
'Show again':'Mostrar de novo',
'Show or hide waypoints of this colour (right-click: only this colour)':'Mostrar ou ocultar pontos desta cor (clique direito: só esta cor)',
'Show this world (%s)':'Mostrar este mundo (%s)',
'Shrine or chapel':'Santuário ou capela',
'Terrain':'Terreno',
'There is a waypoint here already.':'Já existe um ponto de referência aqui.',
'This quest has no place on the map.':'Esta missão não tem lugar no mapa.',
'Threshold':'Limiar',
'Top view (T)':'Vista de cima (T)',
'Town or settlement':'Cidade ou povoado',
'Towns and strongholds':'Cidades e fortalezas',
'Track on the compass':'Rastrear na bússola',
'Tracked':'Rastreado',
'Vampire realms':'Reinos de vampiros',
'Waypoint at your position (B)':'Ponto de referência onde você está (B)',
'Waypoint placed where you stand.':'Ponto de referência criado onde você está.',
'Waypoint %s':'Ponto %s',
'Waypoints':'Pontos de referência',
'Waypoints (W)':'Pontos de referência (W)',
'Werewolf realms':'Reinos de lobisomens',
'Where you fell and your bed':'Onde você caiu e sua cama',
'You, facing the way you face':'Você, virado para onde você olha',
'You have no quests. Talk to the people of a town to be given some.':'Você não tem missões. Fale com o povo de uma cidade para receber algumas.',
'You have %s waypoints. Delete one first.':'Você tem %s pontos de referência. Apague um antes.',
'Your bed or respawn point':'Sua cama ou ponto de renascimento',
'Your own waypoint':'Seu próprio ponto de referência',
'Your waypoints':'Seus pontos de referência',
'Zoom in (+)':'Aproximar (+)',
'Zoom out (-)':'Afastar (-)',
}

# the structure models on the map (docs/ATLAS.md section 13)
# polish pass: the follow key, the power plate, the death mark setting, the previews of the options and two more pictures of the map
PT.update({'You have no quests to follow.':'Você não tem missões para seguir.','Stopped following %s':'Deixou de seguir %s','Following %s':'Seguindo %s',
 'Make a waypoint where you fall':'Marcar o lugar da queda','Pact power plate':'Placa de poder do pacto','Left':'Esquerda','Right':'Direita','Follow or unfollow quest':'Seguir ou deixar a missão','Waypoint':'Ponto de referência',
 'A cathedral':'Uma catedral','A mine':'Uma mina'})
PT.update({'Structure models':'Modelos das estruturas','Hide the icon on a close model':'Ocultar ícone perto do modelo'})
PT.update({'Real blocks in 3D':'Blocos reais em 3D','3D detail':'Detalhe 3D'})
PT.update({k:v for k,v in PT_OLD.items() if k not in PT})
# lines that are the same word in both languages but must exist in the file
RAW={'noctis.t.nether.b5ed296386':'Nether','noctis.ui.atlas.compass.n':'N','noctis.ui.atlas.compass.s':'S','noctis.ui.atlas.compass.e':'L','noctis.ui.atlas.compass.w':'O'}

# the names of the keys in the Controls screen (not found by the scan of the sources: the game reads them by key)
KEYS={'key.noctis.compass':('Show or hide the compass','Mostrar ou ocultar a bússola'),
 'key.noctis.map':('Open the world map','Abrir o mapa do mundo'),
 'key.noctis.waypoint':('Waypoint where you stand','Ponto de referência onde você está'),
 'key.noctis.atlas_options':('Options of the compass and the map','Opções da bússola e do mapa'),
 'key.noctis.follow_quest':('Follow or stop following the quest','Seguir ou parar de seguir a missão')}

PT_NEW={'Icon style': 'Estilo dos ícones', 'Skyrim (white)': 'Skyrim (branco)', 'Coloured': 'Colorido', 'Colour dot under waypoints': 'Ponto de cor sob cada ponto', 'A stronghold of the vampire courts': 'Uma fortaleza das cortes vampíricas', 'A den of the werewolf clans': 'Uma toca dos clãs de lobisomens', 'A post of the hunter orders': 'Um posto das ordens de caçadores', 'The arena of a boss': 'A arena de um chefe', 'A quest you do not follow': 'Uma missão que você não segue', 'A quest ready to hand in': 'Uma missão pronta para entregar', 'A lesser Nemesis (rank 1 or 2)': 'Um Nêmesis menor (posto 1 ou 2)', 'A great Nemesis (rank 5 or 6)': 'Um grande Nêmesis (posto 5 ou 6)', 'Compass and map options': 'Opções da bússola e do mapa', 'Compass': 'Bússola', 'Show the compass': 'Mostrar a bússola', 'Position': 'Posição', 'Top': 'Em cima', 'Bottom': 'Embaixo', 'Width': 'Largura', 'Opacity': 'Opacidade', 'Distances': 'Distâncias', 'Off': 'Desligado', 'Followed quest': 'Missão seguida', 'Every marker': 'Todos os pontos', 'Blood Level': 'Nível de Sangue', 'Right of the strip': 'À direita', 'Left of the strip': 'À esquerda', 'The compass shows': 'A bússola mostra', 'Quest places': 'Lugares de missões', 'Discovered places': 'Lugares descobertos', 'Places at once': 'Lugares ao mesmo tempo', 'The Nemesis you track': 'O Nêmesis que você rastreia', 'Your waypoints': 'Seus pontos de referência', 'Where you fell, your bed': 'Onde você caiu, sua cama', 'The Discovered line': 'A linha "Descoberto"', 'Title when a place is found': 'Título ao achar um lugar', 'In the world': 'No mundo', 'Waypoint beacons': 'Faróis dos pontos de referência', 'Beacons at once': 'Faróis ao mesmo tempo', 'Beacons fade out by': 'Faróis somem até', 'Keep the vanilla bars': 'Manter as barras originais', 'Hide the experience bar': 'Ocultar a barra de experiência', 'Map': 'Mapa', 'Quality': 'Qualidade', 'Low': 'Baixa', 'Medium': 'Média', 'High': 'Alta', 'Names': 'Nomes', 'Few': 'Poucos', 'Normal': 'Normal', 'Many': 'Muitos', 'Terrain memory': 'Memória do terreno', 'Disk cache': 'Cache em disco', 'Grid at the start': 'Grade ao abrir', 'Fog of war at the start': 'Névoa ao abrir', 'Key hints bar': 'Barra de dicas de teclas', 'Open the side panel': 'Abrir o painel lateral', 'Keys (change them in Controls)': 'Teclas (mude em Controles)', 'Open the map': 'Abrir o mapa', 'Show or hide the compass': 'Mostrar ou ocultar a bússola', 'Waypoint where you stand': 'Ponto onde você está', 'These options': 'Estas opções', 'Restore the defaults': 'Restaurar o padrão', 'Done': 'Pronto', 'Options of the compass and the map (P)': 'Opções da bússola e do mapa (P)', 'P: options of the compass and the map': 'P: opções da bússola e do mapa'}

def main():
 en=json.load(open(LANG/'en_us.json',encoding='utf8'))
 pt=json.load(open(LANG/'pt_br.json',encoding='utf8'))
 by_key={}
 for text,tr in PT.items():
  found=False
  # the same text with a colour code in front has its own key; the line never carries the code
  for lead in ('','§6','§c','§e','§a','§7'):
   k=i18n.key(lead+text)
   if k in en:by_key[k]=tr;found=True
  if not found:print('no English key for',repr(text))
 by_key.update(RAW)
 for text,tr in PT_NEW.items():
  for lead in ('',):
   k=i18n.key(text)
   if k in en:
    if k not in pt:by_key[k]=tr
    elif pt[k]!=tr:print('kept existing',repr(text),'->',repr(pt[k]))
   else:print('no English key for',repr(text))
 for k,(e,p) in KEYS.items():
  by_key[k]=p
  if en.get(k)!=e:
   en[k]=e
   (LANG/'en_us.json').write_text(json.dumps(dict(sorted(en.items())),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 n=0
 for k,v in by_key.items():
  if pt.get(k)!=v:pt[k]=v;n+=1
 out=dict(sorted(pt.items()))
 (LANG/'pt_br.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print('atlas_pt: %d lines set, %d texts known'%(n,len(by_key)))
main()
