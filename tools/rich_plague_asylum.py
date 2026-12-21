"""The Plague Asylum (plague_asylum): a Victorian ward-house that treated hunger as a disease and the hungry as patients.

Identity: pale tile, brick, iron bars and enamel; clinical, numbered, cold. Everything has a label and nothing is clean. The lore is Dr Aldous Pym's: he
believed the thirst of the bitten was a fever that cold, restraint and patience would break, and Patient Fourteen (the Gorged One, docs/LORE.md) is his
case that did not. The generator's wards and cells are kept; this profile gives each of the 21 rooms its own role (admission ward, hydrotherapy,
operating theatre, fever ward, records, pharmacy, chapel, morgue, strongroom), its sets, chests, sign and chart, and dresses the clock tower's floors.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dungeon_lore import Lore  # noqa: E402
from castle_loot import item, pool  # noqa: E402

SID = 'plague_asylum'
STYLE = 'pale'
BARREL = ('v', 'barrel|facing=up')
CAULDRON = ('v', 'cauldron')


def T(n):
    return 'rich/plague_asylum/' + n


LORE = Lore(SID, {
    'admission': (['Admissions', 'Name. Age.', 'Appetite.'], ['Admissões', 'Nome. Idade.', 'Apetite.']),
    'hydro': (['Hydrotherapy', 'Cold water,', 'warm manners'], ['Hidroterapia', 'Água fria,', 'modos gentis']),
    'surgery': (['Operating', 'Theatre', 'Gallery above'], ['Sala de', 'Cirurgia', 'Galeria acima']),
    'observation': (['Ward B', 'Observation', 'Do not feed'], ['Ala B', 'Observação', 'Não alimentar']),
    'convalescent': (['Convalescent', 'Ward', 'Quiet, please'], ['Ala de', 'Convalescença', 'Silêncio, por favor']),
    'isolation': (['Isolation', 'Cells', 'Knock first'], ['Celas de', 'Isolamento', 'Bata antes']),
    'ward_c': (["Women's", 'Ward C', 'Visiting: never'], ['Ala Feminina', 'C', 'Visitas: nunca']),
    'treatment': (['Treatment', 'Room', 'Straps on'], ['Sala de', 'Tratamento', 'Correias presas']),
    'dissection': (['Dissection', 'Room', 'Gloves'], ['Sala de', 'Dissecação', 'Luvas']),
    'dangerous': (['Dangerous', 'Ward', 'Two keys'], ['Ala', 'Perigosa', 'Duas chaves']),
    'records': (['Patient', 'Records', 'Numbered, not named'], ['Prontuários', 'Numerados,', 'não nomeados']),
    'fever': (['Fever Ward', 'Windows shut'], ['Ala da Febre', 'Janelas fechadas']),
    'reception': (['Reception', 'Matron on', 'duty'], ['Recepção', 'Matrona de', 'plantão']),
    'dayroom': (['Day Room', 'Chess, cards,', 'silence'], ['Sala de Dia', 'Xadrez, cartas,', 'silêncio']),
    'chapel': (['Asylum Chapel', 'Prayer is', 'permitted'], ['Capela', 'A oração é', 'permitida']),
    'pharmacy': (['Pharmacy', 'Laudanum', 'signed for'], ['Farmácia', 'Láudano', 'assinado']),
    'library': (["Superintendent's", 'Library', 'By appointment'], ['Biblioteca do', 'Superintendente', 'Com hora marcada']),
    'restraint': (['Restraint', 'Room', 'Last resort'], ['Sala de', 'Contenção', 'Último recurso']),
    'morgue': (['Morgue', 'Count on', 'entry and exit'], ['Necrotério', 'Conte na', 'entrada e saída']),
    'strongroom': (['Strongroom', "Patients'", 'valuables'], ['Cofre', 'Pertences dos', 'pacientes']),
    'clock': (['Clock Tower', 'Winding:', 'Mondays'], ['Torre do Relógio', 'Corda:', 'segundas']),
    'boiler': (['Boiler', 'Do not', 'ask what burns'], ['Caldeira', 'Não pergunte', 'o que queima']),
    'laundry': (['Laundry', 'Linen by', 'number'], ['Lavanderia', 'Roupa por', 'número']),
    'bell': (['Matron', 'Ring once'], ['Matrona', 'Toque uma vez']),
}, {
    'admissions': ("The Admissions Register", 'Matron Hester Vane', [
        ('Admitted: a baker, a curate, a boy who bit his nurse and cried afterwards. Reason for admission, all three: appetite. I wrote it in ink because pencil is for the curable.',
         'Admitidos: um padeiro, um coadjutor, um menino que mordeu a enfermeira e chorou depois. Motivo da admissão, os três: apetite. Escrevi a tinta porque lápis é para os curáveis.'),
        ('No visitors after the fourteenth. The superintendent says the fourteenth is not a patient, he is a colleague. The superintendent does not sleep on this floor.',
         'Sem visitas depois do décimo quarto. O superintendente diz que o décimo quarto não é paciente, é colega. O superintendente não dorme neste andar.'),
    ]),
    'hydro': ("Notes on the Cold Cure", 'Dr Aldous Pym', [
        ('Immersion at forty degrees for one hour reduces the desire for blood by a third, as measured by the number of attempts to bite the orderly. Two hours reduce it by a half. Three hours, the patient stops biting. I have decided this is progress.',
         'Imersão a quarenta graus por uma hora reduz o desejo de sangue em um terço, medido pelo número de tentativas de morder o enfermeiro. Duas horas, pela metade. Três horas, o paciente para de morder. Decidi que isso é progresso.'),
    ]),
    'surgeon': ("Operating Notes", 'Dr Aldous Pym', [
        ('Operation 41: no pulse, no breath, the wound closes before I finish the suture. I asked the patient to tell me when it hurt. He said it never did. I have not been able to forgive him for that.',
         'Operação 41: sem pulso, sem respiração, a ferida fecha antes de eu terminar a sutura. Pedi ao paciente que me dissesse quando doesse. Ele disse que nunca doeu. Não consegui perdoá-lo por isso.'),
    ]),
    'observation': ("Ward B Chart", 'Nurse Odile Crane', [
        ('Bed 3 does not blink. Bed 4 does not stop. Bed 5 asked me for water, drank it, and thanked me in a voice that was not his own. I changed shifts.',
         'A cama 3 não pisca. A cama 4 não para. A cama 5 me pediu água, bebeu e me agradeceu com uma voz que não era a dele. Troquei de turno.'),
    ]),
    'fever': ("Fever Ward Log", 'Nurse Odile Crane', [
        ('Temperature: low. Pulse: none. The fever ward has no fever. It has thirty beds and the same complaint. Dr Pym says the complaint is the disease. I say the disease is Dr Pym.',
         'Temperatura: baixa. Pulso: nenhum. A ala da febre não tem febre. Tem trinta camas e a mesma queixa. O Dr. Pym diz que a queixa é a doença. Eu digo que a doença é o Dr. Pym.'),
    ]),
    'records': ("Case Fourteen", 'Dr Aldous Pym', [
        ('Patient Fourteen presented in the third winter. Thirst without end. I fed him broth, then blood, then more blood. He stopped asking. That should have frightened me, and instead I wrote: cured.',
         'O Paciente Catorze apresentou-se no terceiro inverno. Sede sem fim. Dei-lhe caldo, depois sangue, depois mais sangue. Ele parou de pedir. Isso deveria ter me assustado, e eu escrevi: curado.'),
        ('Addendum: he is not cured. He is full. I have locked the lower door and kept the key. The ward is quieter now, and every night something under it is very, very patient.',
         'Adendo: ele não está curado. Está saciado. Tranquei a porta inferior e fiquei com a chave. A ala está mais quieta agora, e toda noite algo sob ela é muito, muito paciente.'),
    ]),
    'matron': ("The Matron's Keys", 'Matron Hester Vane', [
        ('Key one: the ward. Key two: the stair. Key three: the pharmacy, which I do not trust anyone else to hold. Key four I lost in the second winter and have been afraid since of what it opens.',
         'Chave um: a ala. Chave dois: a escada. Chave três: a farmácia, que não confio a ninguém mais. A chave quatro perdi no segundo inverno e desde então tenho medo do que ela abre.'),
    ]),
    'pharmacy': ("Dispensing Book", 'Apothecary Lucan Moss', [
        ('Laudanum, forty doses. Garlic water, a hundred, untouched, because Dr Pym says superstition is a symptom. Holy water, none, because the chaplain took it for the chapel and has not been seen since.',
         'Láudano, quarenta doses. Água de alho, cem, intocadas, porque o Dr. Pym diz que superstição é sintoma. Água benta, nenhuma, porque o capelão a levou para a capela e não foi mais visto.'),
    ]),
    'chaplain': ("The Chaplain's Last Page", 'Father Ambrose', [
        ('I read the office to a room of patients who sat very still and did not breathe, and when I finished they said Amen in the order of their bed numbers. I have stopped reading aloud.',
         'Li o ofício a uma sala de pacientes que ficaram muito quietos e não respiravam, e quando terminei disseram Amém na ordem dos números das camas. Parei de ler em voz alta.'),
    ]),
    'morgue': ("The Morgue Book", 'Orderly Brick', [
        ('In: nine. Out: seven. Where the other two went is not in the book, because the book is for bodies and these were not. Do not ask Matron. Do not ask the doctor. Count the drawers instead.',
         'Entrada: nove. Saída: sete. Para onde foram os outros dois não está no livro, porque o livro é para corpos e estes não eram. Não pergunte à Matrona. Não pergunte ao doutor. Conte as gavetas.'),
    ]),
    'clock': ("The Clock Keeper's Note", 'Orderly Brick', [
        ('The clock has stopped four times. Each time the patients woke at once, sat up, and listened. I wound it again. Each time they lay down, slowly, like men who have been told to wait.',
         'O relógio parou quatro vezes. Toda vez os pacientes acordaram juntos, sentaram e escutaram. Dei corda de novo. Toda vez deitaram devagar, como homens a quem mandaram esperar.'),
    ]),
    'restraint': ("Restraint Log", 'Orderly Brick', [
        ('Straps are for the patient. Locks are for me. I have used both and slept with neither.',
         'As correias são para o paciente. As trancas são para mim. Usei ambas e dormi sem nenhuma.'),
    ]),
    'pym': ("Dr Pym's Letter", 'Dr Aldous Pym', [
        ('To whoever opens the lower door: he is not angry. That is what I could not make anyone understand. He is not angry and he is not mad. He is only very hungry, and he has been taught patience by the best teacher I ever hired.',
         'A quem abrir a porta inferior: ele não está com raiva. Isso eu não consegui fazer ninguém entender. Ele não está com raiva e não está louco. Está apenas com muita fome, e aprendeu paciência com o melhor professor que contratei.'),
    ]),
}, {})


# small notices hung on the walls of every room of a theme (tools/dungeon_rich.wall_notes)
LORE.signs.update({
    'n_bed': (['Bed numbers', 'are not names.'], ['Números de cama', 'não são nomes.']),
    'n_wash': (['Wash hands.', 'Wash again.'], ['Lave as mãos.', 'Lave de novo.']),
    'n_meal': (['Meals at six.', 'Broth only.'], ['Refeição às seis.', 'Só caldo.']),
    'n_quiet': (['Quiet,', 'please.'], ['Silêncio,', 'por favor.']),
    'n_staff': (['Staff only', 'after dark.'], ['Só funcionários', 'depois do escuro.']),
    'n_nofeed': (['Do not feed', 'the patients.'], ['Não alimente', 'os pacientes.']),
    'n_straps': (['Straps on', 'before talking.'], ['Correias antes', 'de conversar.']),
    'n_cold': (['Cold bath:', 'one hour.'], ['Banho frio:', 'uma hora.']),
    'n_knock': (['Knock first.', 'Then step', 'back.'], ['Bata primeiro.', 'Depois', 'recue.']),
    'n_count': (['Count the', 'drawers.'], ['Conte as', 'gavetas.']),
    'n_ledger': (['Initial every', 'entry.'], ['Rubrique cada', 'registro.']),
    'n_clock': (['The clock is', 'always right.'], ['O relógio está', 'sempre certo.']),
    'n_keys': (['Keys return', 'to Matron.'], ['Chaves voltam', 'à Matrona.']),
    'n_pray': (['Prayer is', 'permitted.'], ['A oração é', 'permitida.']),
    'n_amen': (['Amen is not', 'a headcount.'], ['Amém não é', 'contagem.']),
    'n_visit': (['Visiting:', 'never.'], ['Visitas:', 'nunca.']),
})
LORE.notes = {'service': ['n_bed', 'n_wash', 'n_meal', 'n_quiet', 'n_staff', 'n_nofeed', 'n_visit'], 'crypt': ['n_straps', 'n_cold', 'n_knock', 'n_count', 'n_wash'],
              'living': ['n_ledger', 'n_clock', 'n_keys', 'n_quiet', 'n_visit'], 'holy': ['n_pray', 'n_amen', 'n_quiet']}

LORE.signs.update({
    'n_pym': (['Dr Pym sees', 'no one before', 'noon.'], ['Dr. Pym não vê', 'ninguém antes', 'do meio-dia.']),
    'n_slate': (['Slates are', 'wiped at', 'dawn.'], ['Lousas são', 'limpas ao', 'amanhecer.']),
    'n_toll': (['Count the', 'bells. Do not', 'count back.'], ['Conte os', 'sinos. Não', 'conte de volta.']),
    'n_door': (['Doors lock', 'from the', 'outside.'], ['Portas trancam', 'por', 'fora.']),
    'n_pill': (['Dose by', 'weight, not', 'by plea.'], ['Dose por', 'peso, não por', 'súplica.']),
    'n_hair': (['Hair is cut', 'on arrival.'], ['O cabelo é cortado', 'na chegada.']),
    'n_bath': (['Baths are', 'for the cold,', 'not the clean.'], ['Banhos são', 'para o frio,', 'não limpeza.']),
    'n_lull': (['Lullaby hour:', 'eight. Hum', 'in tune.'], ['Hora da canção:', 'oito. Cante', 'afinado.']),
    'n_post': (['Post is read', 'by Matron', 'first.'], ['A correspondência', 'é lida pela', 'Matrona antes.']),
    'n_names': (['Patients have', 'numbers. Forget', 'the rest.'], ['Pacientes têm', 'números. Esqueça', 'o resto.']),
    'n_moon': (['Full moon:', 'double straps.'], ['Lua cheia:', 'correias duplas.']),
    'n_lime': (['Lime the', 'floor after.'], ['Cal no chão', 'depois.']),
    'n_cough': (['Cough into', 'the cloth.', 'Burn it.'], ['Tussa no', 'pano. Queime', 'depois.']),
    'n_hush2': (['Screams are', 'weather.', 'Do not log.'], ['Gritos são', 'clima.', 'Não registre.']),
    'n_ward': (['Ward 4 is', 'not on the', 'plan.'], ['A ala 4 não', 'consta da', 'planta.']),
    'n_shut': (['Shutters stay', 'shut by', 'order.'], ['Janelas ficam', 'fechadas por', 'ordem.']),
})
LORE.notes['service'] += ['n_slate', 'n_hair', 'n_bath', 'n_lime', 'n_cough']
LORE.notes['crypt'] += ['n_door', 'n_pill', 'n_moon', 'n_hush2', 'n_ward', 'n_toll']
LORE.notes['living'] += ['n_pym', 'n_post', 'n_names', 'n_shut', 'n_ward', 'n_lull']
LORE.notes['holy'] += ['n_lull', 'n_toll', 'n_names', 'n_hush2']

LANTERN_GAP = 6

LOOT = {
    'ward': [pool([item('minecraft:paper', 8, 2, 5), item('minecraft:glass_bottle', 8, 1, 4), item('minecraft:white_wool', 8, 2, 6), item('minecraft:bread', 8, 1, 3), item('minecraft:milk_bucket', 3),
                   item('minecraft:golden_carrot', 4, 1, 2), item('minecraft:string', 6, 2, 5), item('minecraft:bone_meal', 6, 2, 6)], 2, 4)],
    'surgical': [pool([item('minecraft:shears', 5), item('minecraft:iron_nugget', 10, 3, 9), item('minecraft:glass_bottle', 8, 2, 5), item('minecraft:spider_eye', 6, 1, 3), item('minecraft:string', 8, 2, 6),
                       item('minecraft:potion', 5), item('minecraft:golden_apple', 1), item('minecraft:experience_bottle', 4, 1, 2), item('minecraft:iron_ingot', 6, 1, 3)], 3, 5)],
    'pharmacy': [pool([item('minecraft:potion', 8), item('minecraft:glass_bottle', 10, 2, 6), item('minecraft:glowstone_dust', 8, 2, 6), item('minecraft:redstone', 8, 2, 6), item('noctis:garlic', 6, 2, 5),
                       item('minecraft:fermented_spider_eye', 5), item('minecraft:nether_wart', 6, 2, 5), item('minecraft:splash_potion', 3), item('minecraft:honey_bottle', 4, 1, 2)], 3, 5)],
    'records': [pool([item('minecraft:paper', 12, 3, 9), item('minecraft:book', 10, 1, 3), item('minecraft:ink_sac', 8, 1, 4), item('minecraft:writable_book', 5), item('minecraft:name_tag', 4),
                      item('minecraft:enchanted_book', 3), item('minecraft:clock', 3), item('minecraft:compass', 3)], 3, 5)],
    'matron': [pool([item('minecraft:iron_nugget', 10, 3, 9), item('minecraft:tripwire_hook', 6, 1, 2), item('minecraft:gold_nugget', 8, 3, 8), item('minecraft:bread', 6, 1, 3), item('minecraft:candle', 6, 2, 5),
                     item('minecraft:book', 5), item('minecraft:emerald', 4, 1, 3), item('minecraft:white_bed', 2)], 3, 4)],
    'chapel': [pool([item('minecraft:candle', 10, 2, 6), item('minecraft:book', 8, 1, 2), item('minecraft:bread', 8, 1, 3), item('minecraft:gold_nugget', 8, 3, 8), item('minecraft:glass_bottle', 6, 1, 3),
                     item('minecraft:experience_bottle', 4, 1, 2), item('noctis:garlic_braid', 3)], 3, 4)],
    'morgue': [pool([item('minecraft:bone', 12, 2, 8), item('minecraft:rotten_flesh', 10, 2, 6), item('minecraft:gold_nugget', 8, 3, 9), item('minecraft:iron_nugget', 6, 2, 6), item('minecraft:amethyst_shard', 5, 1, 4),
                     item('minecraft:coal', 6, 2, 5), item('minecraft:enchanted_book', 3)], 3, 5)],
    'valuables': [pool([item('minecraft:gold_ingot', 10, 2, 7), item('minecraft:emerald', 8, 2, 6), item('minecraft:gold_nugget', 10, 4, 12), item('minecraft:diamond', 3), item('minecraft:name_tag', 4),
                        item('minecraft:clock', 4), item('minecraft:enchanted_book', 3), item('noctis:royal_garnet', 3, 1, 2)], 4, 6)],
}

TILE = ('white_terracotta', 'light_gray_terracotta', 4)
TILE2 = ('smooth_stone', 'white_terracotta', 4)

# role -> spec
ROLES = {
    'admission': dict(floor=TILE, walls=(['dawn_hutch', 'library_scroll_rack', 'pale_wall_mirror', 'dawn_hutch'], None, 3), islands=(['desk', 'bench', 'crates'], 4, 3), chests=[T('ward')],
                      sign='admission', book=('The Admissions Register', 'Matron Hester Vane', 'admissions'), layers='service', density=.06, asked=12),
    'hydro': dict(floor=TILE2, walls=(['pale_wall_mirror', 'holy_water_font', CAULDRON, 'dawn_hutch'], None, 3), islands=(['cauldron', 'bench'], 4, 3), chests=[T('ward')],
                  sign='hydro', book=('Notes on the Cold Cure', 'Dr Aldous Pym', 'hydro'), layers='crypt', density=.05, asked=10),
    'surgery': dict(floor=TILE2, walls=(['library_alchemist_shelf', 'pale_mortuary_slab', 'library_scroll_rack', 'pale_wall_mirror'], None, 2), islands=(['prop:pale_mortuary_slab', 'cauldron'], 4, 3),
                    chests=[T('surgical'), T('surgical')], sign='surgery', book=('Operating Notes', 'Dr Aldous Pym', 'surgeon'), layers='crypt', density=.05, asked=12),
    'observation': dict(floor=TILE, walls=(['dawn_hutch', 'library_scroll_rack', 'pale_wall_mirror'], None, 3), islands=(['bedroll', 'bench'], 3, 2), chests=[T('ward')],
                        sign='observation', book=('Ward B Chart', 'Nurse Odile Crane', 'observation'), layers='service', density=.05, asked=12),
    'beds': dict(floor=TILE, walls=(['dawn_hutch', 'pale_wall_mirror', 'library_scroll_rack', BARREL], None, 3), islands=(['bedroll', 'bedroll', 'bench'], 3, 2), chests=[T('ward')],
                 layers='service', density=.05, asked=12),
    'isolation': dict(floor=TILE2, walls=(['street_prisoner_cage', 'dawn_hutch', 'street_prisoner_cage', 'library_scroll_rack'], None, 3), islands=(['cage', 'bench'], 4, 3), chests=[T('matron')],
                      layers='crypt', density=.06, asked=10),
    'fever': dict(floor=TILE, walls=(['dawn_hutch', 'pale_wall_mirror', 'library_alchemist_shelf', BARREL], None, 3), islands=(['bedroll'], 3, 2), chests=[T('ward')],
                  sign='fever', book=('Fever Ward Log', 'Nurse Odile Crane', 'fever'), layers='service', density=.05, asked=14),
    'treatment': dict(floor=TILE2, walls=(['torture_rack', 'pale_wall_mirror', 'library_alchemist_shelf', 'iron_maiden'], None, 3), islands=(['station:rack', 'station:rack_basin', 'station:interrogation', 'station:irons', 'cage'], 4, 3), chests=[T('surgical')],
                      sign='treatment', layers='crypt', density=.06, asked=10),
    'records': dict(floor=('spruce_planks', 'dark_oak_planks', 4), beams=True, shelves=(['north', 'south'], 6), walls=(['pale_bookcase', 'library_scroll_rack', 'pale_reading_lectern', 'dawn_desk'], ('west', 'east'), 1),
                    islands=(['stacks', 'desk'], 3, 3), chests=[T('records')], sign='records', book=('Case Fourteen', 'Dr Aldous Pym', 'records'), layers='living', density=.05, asked=16),
    'reception': dict(floor=TILE, walls=(['dawn_hutch', 'pale_bookcase', 'pale_ivory_clock', 'pale_wall_mirror', 'library_scroll_rack'], None, 2), islands=(['desk', 'bench', 'lamp'], 4, 3),
                      chests=[T('matron')], sign='reception', book=("The Matron's Keys", 'Matron Hester Vane', 'matron'), carpet=('white_carpet', 'runner'), layers='living', density=.05, asked=14),
    'dayroom': dict(floor=('spruce_planks', 'dark_oak_planks', 4), walls=(['pale_bookcase', 'pale_wall_mirror', 'pale_ivory_clock', 'dawn_hutch'], None, 2), islands=(['table', 'sofa', 'table', 'bench'], 4, 3),
                    chests=[T('ward')], sign='dayroom', carpet=('white_carpet', 'full'), layers='living', density=.05, asked=14),
    'chapel': dict(walls=(['penitent_candle_rack', 'pale_angel_statue', 'pale_reliquary_niche', 'iron_crucifix'], ('west', 'east'), 3), islands=(['candelabra', 'brazier'], 5, 3), chests=[T('chapel')],
                   sign='chapel', book=("The Chaplain's Last Page", 'Father Ambrose', 'chaplain'), layers='holy', density=.04, asked=14),
    'pharmacy': dict(floor=TILE2, walls=(['library_alchemist_shelf', 'dawn_hutch', 'library_alchemist_shelf', 'pale_wall_mirror'], None, 2), islands=(['desk', 'cauldron', 'crates'], 4, 3),
                     chests=[T('pharmacy'), T('pharmacy')], sign='pharmacy', book=('Dispensing Book', 'Apothecary Lucan Moss', 'pharmacy'), layers='living', density=.05, asked=12),
    'library': dict(floor=('spruce_planks', 'dark_oak_planks', 4), beams=True, shelves=(['north', 'south'], 5), walls=(['pale_bookcase', 'library_globe', 'library_scroll_rack', 'pale_reading_lectern'], ('west', 'east'), 1),
                    islands=(['stacks', 'desk', 'sofa'], 3, 3), chests=[T('records')], sign='library', book=("Dr Pym's Letter", 'Dr Aldous Pym', 'pym'), carpet=('white_carpet', 'runner'), layers='living', density=.05, asked=16),
    'restraint': dict(floor=TILE2, walls=(['torture_rack', 'iron_maiden', 'torture_rack', 'chained_skeleton'], None, 3), islands=(['at:gibbets:0.5:0.5:0', 'at:gibbets:0.3:0.5:0', 'at:gibbets:0.7:0.5:0', 'at:gibbets:0.5:0.36:0', 'at:gibbets:0.5:0.64:0', 'at:cage_block:0.12:0.5:0', 'at:cage_block:0.88:0.5:0', 'at:jailer:0.88:0.33:0',
                                'at:rack:0.17:0.22:0', 'at:interrogation:0.38:0.22:0', 'at:irons:0.58:0.22:0', 'at:rack_basin:0.8:0.22:0',
                                'at:surgical:0.17:0.78:0', 'at:rack:0.4:0.78:0', 'at:interrogation:0.62:0.78:0', 'at:irons:0.82:0.78:0'], 4, 3), chests=[T('surgical')],
                      sign='restraint', book=('Restraint Log', 'Orderly Brick', 'restraint'), layers='crypt', density=.06, asked=10),
    'morgue': dict(floor=('polished_blackstone_bricks', 'cracked_stone_bricks', 4), walls=(['pale_mortuary_slab', 'pale_ossuary_shelf', 'crypt_urn', 'pale_mortuary_slab', 'pale_reliquary_niche'], None, 2),
                   islands=(['ossuary', 'coffin', 'grave'], 3, 2), chests=[T('morgue')], sign='morgue', book=('The Morgue Book', 'Orderly Brick', 'morgue'), layers='crypt', density=.07, asked=14),
    'strongroom': dict(walls=(['dawn_trunk', 'dawn_armour_stand', 'dawn_hutch', 'library_scroll_rack'], None, 2), islands=(['plinth', 'crates'], 3, 2), chests=[(T('valuables'), dict(near=(0, 0))), T('valuables')],
                       sign='strongroom', layers='living', density=.05, asked=8),
}

# what each room is for (tools/castle_kit.FUNC_LAYERS: its litter, its item frames, the scatter it may hold)
FUNCTION = dict(admission='hall', hydro='ward', surgery='surgery', observation='ward', beds='ward', isolation='prison', fever='ward', treatment='surgery', records='library',
                reception='hall', dayroom='dining', chapel='chapel', pharmacy='lab', library='library', restraint='torture', morgue='crypt', strongroom='treasury')
CLEAR_ROLES = {'admission', 'hydro', 'observation', 'beds', 'fever', 'treatment', 'restraint', 'pharmacy', 'dayroom'}   # the generator's first layer (cots in a day room, racks in a bath house) is wrong for these
KIND = dict(admission='reception_ward', hydro='bathhouse', surgery='surgery', observation='ward', beds='ward', isolation='prison_block', fever='ward', treatment='treatment_room',
            records='records', reception='watch_room', dayroom='dayroom', chapel='chapel', pharmacy='pharmacy', library='library', restraint='restraint_room', morgue='morgue',
            strongroom='strongroom')
for _role, _spec in ROLES.items():
    _spec['function'] = FUNCTION[_role]
    _spec['kind'] = KIND[_role]
    if _role in CLEAR_ROLES:
        _spec['clear'] = True

BY_POS = {
    ('prison_block', 10, 14, 22): 'admission', ('torture_chamber', 10, 48, 22): 'hydro', ('prison_block', 10, 14, 29): 'observation', ('surgery', 10, 48, 29): 'surgery',
    ('ward', 10, 14, 36): 'beds', ('prison_block', 10, 48, 36): 'isolation', ('prison_block', 86, 14, 22): 'admission', ('torture_chamber', 86, 48, 22): 'treatment',
    ('surgery', 86, 14, 29): 'surgery', ('prison_block', 86, 48, 29): 'isolation', ('library', 86, 14, 36): 'records', ('ward', 86, 48, 36): 'fever',
    ('watch_room', 34, 36, 22): 'reception', ('ward', 60, 36, 22): 'dayroom', ('chapel', 34, 36, 29): 'chapel', ('surgery', 60, 36, 29): 'pharmacy',
    ('library', 34, 36, 36): 'library', ('torture_chamber', 60, 36, 36): 'restraint', ('antechamber', 40, 12, 6): 'morgue', ('treasury', 88, 14, 6): 'strongroom',
}
KINDS = {f'{k}@{x},{z},{y}': ROLES[role] for (k, x, z, y), role in BY_POS.items()}
KINDS['flooded'] = None
del KINDS['flooded']

# ------------------------------------------------------------------ the clock tower (52..68 x 56..68, floors at 28, 34, 40 on the generator's six-block rhythm)
TW_CLOCK = [
    dict(props=['dawn_hutch', 'pale_ivory_clock', 'pale_bookcase', 'dawn_desk'], centre=['desk'], sign='clock', book=("The Clock Keeper's Note", 'Orderly Brick', 'clock'), chest=T('matron'), layers='living'),
    dict(props=['pale_ivory_clock', 'library_scroll_rack', 'dawn_hutch'], layers='living', density=.04),
]
TOWERS = []


def extra(kit, P, lore):
    """Outside: the two graveyards are the generator's; add benches, lamps and a notice board to the forecourt strip in front of the clock tower."""
    # tools/walk_check.py: the ruined chapel over the exit shaft (exit_hut at x 114, z 25) has a one-wide, three-deep trench at z 28 between its door and the
    # shaft room, so on foot nobody reaches the shaft, the drowned treasury under it or its eight chests. The trench is floored.
    for x in range(111, 118):
        for y in (20, 21, 22):
            if kit.t.at(x, y, 28) in (None, 'air'):
                kit.t.put(x, y, 28, 'cobbled_deepslate' if y < 22 else 'stone_bricks')
    zones = []
    z = kit.zone((50, 69, 70, 76), 22, 'forecourt', h=8)
    kit.islands(z, ['bench', 'lamp', 'prop:dawn_notice_board', 'bench', 'lamp'], pitch=4, inset=1, seed=3)
    kit.layers(z, 'service', density=.04, webs=False, frames=0, seed=1)
    zones.append(z)
    return zones


import lore_phase6  # noqa: E402  (phase 6: more distinct notices per theme)
lore_phase6.extend(LORE)
