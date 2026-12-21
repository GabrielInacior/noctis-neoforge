"""Word lists of the place-name generator (docs/PLACE_NAMES.md). Proper nouns are invented or ordinary given names and
surnames; they are never translated. One entry per word, lowercase, split on whitespace. tools/place_names.py reads this
file, checks it and writes src/main/resources/data/noctis/places/lexicon.json, which PlaceNames.java loads.

A culture has these lists (a list a culture does not use may be absent):
  pre   first halves of fused compounds        mid   short joiners between pre and suf
  suf   second halves of fused compounds       given given names (an entry ending in :f or :m also sets the saint gender)
  surn  surnames                               saint saint names, written as name:f or name:m

Forms (weight, kind, parts): a part starting with ~ is fused to the one before it, any other part starts a new word.
Kind '' is a plain name, 'p' a person's name (only for places named after somebody: tombs, manors, mines) and 's' a
saint's name (only for chapels and the like, with the gender of the saint).
"""


def w(s):
    return s.split()


CULTURES = ['house', 'pack', 'order', 'folk', 'dead', 'wild', 'forge']

LEX = {}

# ---------------------------------------------------------------------------------------------------- house
LEX['house'] = {
    'pre': w('''vharn mor sable vel nox ash ver mal dren kar lor ves ilm ser thal cor vael orm sel nar bel dar eth isk mir ull zar
      cael dru fen gal hel jor kel lis nev ost pyr rhe sar tor vor wyn xan yor zel aur bran cyr dal eld fal gor hal ith jul kor
      lun mur neth oth pel quin ros syl tav umb vy wen ysol zan ard bal cas dov eron fyr gri hav ire jas kes lil mav nol ova
      pha ren sil tyr val wra yve zir amb bry cro dus elm fro gwen hes ilk jav kyr lav mor sev thes urd vesh wil zeph mourn
      crim ebon garn hollow ivor lorn mist opal rav sorrel umber vesp wane yarr'''),
    'mid': w('a e o i en el or an is ul ath eth ori ena ila ae oth ela ir ar un on'),
    'suf': w('''hald dale vesper mere thorne crest wick vane moor haven stead spire gate ford fell mont vale ridge hollow rune shade
      holm ward mourn veil thrall court hall crown wake grave lace bane reach wynd cairn mark brook garde marrow heath gloam
      sorrow tarn varn stone lorn ley more ham den sey thal wood field march fall gard vigil lament bourne crypt lode mantle
      keld nest peak hurst combe tower wrath hythe'''),
    'given': w('''aldous evander ysolde lucan ravenna octavia cassian dorian viktor mireille anselm cordelia desmond eulalia florian
      galen hortense isidore jocasta lucius marguerite narcisse ophelia percival quentin rosalind sebastian theodora ulric
      valeria wilhelmina xavier yvaine zenobia ambrose balthazar cressida dominic eloise fabian gwendolyn hadrian isolde
      julian lavinia matthias nerissa oswin philippa rupert seraphine tobias ursula vivienne warrick adelind bertrand
      clementine dagmar emeric fiora gideon hester ignatius jessamy kasimir leopold marisol nikolai odalys prosper quillon
      rowena silvan tamsin verity wystan yseult zacharias artemis blaise cosima delphine ennis fenella gaspard helena ivo
      jerome karina lysander mercy nestor orsino pomona raphael sorrel thessaly'''),
    'surn': w('''venn harrow crale moresby thornwick ashgrove blackmere cardew dunmore ellery fairlight gravesend halloran ironside
      jessop kestrel lockhart marlowe nightingale ormsby pembry ravensdale sutter thackeray underhill vance wetherby yarrow
      ashcombe belmont corvin dellacroix everard fenwater gallowglass hargrave inglewood kingsley langdon mortlake northcott
      oakhurst pennywhistle quarles redfern stanhope trevane upton vickery whitlock ainsley bracken calloway dunstan eldred
      farrow gower hollis ingram jarrow kendrick lowell merrick norwood overton pryor ridley sherwood talbot ulverston
      verner winslow yardley'''),
    'forms': [(52, '', ['pre', '~suf']), (9, '', ['pre', '~mid', '~suf']), (8, 'p', ['given', 'surn']), (12, '', ['surn'])],
}

# ---------------------------------------------------------------------------------------------------- pack
LEX['pack'] = {
    'pre': w('''frost hrafn ulf grim skarn bjorn hrim vard sten gar dal rime sleet wolf fang thunder storm iron bone moon howl pelt
      snow raven elk bear hoar drift cold glacier blood ash mist black grey white stag lynx wyrm hawk skoll hati fenrir
      varg ulv orm brand thrym kald jotun nord vinter skog fjall haug eld drak sval tyr hild gunn sigr rask agn berg
      dun falk gor harr jarl knut leif magn odd ragn skeg thor ulr vald yngv ake arn'''),
    'mid': w('a e o i en el or an is ar ul ø ing um on'.replace('ø', 'u')),
    'suf': w('''fang fell holt heim gard mark vik ness dal skog stad bru voll haugr hold hall fjord ford moor wick stead mere thorp
      born by lund tun gil hof kjar rud set strand nes fors fall berg ridge hollow den lair keep reach hale wald wynd
      shield spear maw claw pelt howl mane tooth hide watch'''),
    'given': w('''ulfric hrafn gunnar astrid sigrid bjarne ingrid torvald hilda eirik freya leif ragnhild sven thora ulfhild
      arnulf brenna dag eyvind finna geirr halla ivar jorunn knut lagertha magnus njal oddny ragnar solveig thorkel
      ulla vigdis yrsa asgeir bodil dagny einar frode grettir halvard ingvar jarl kari loki mord nanna olaf runa
      sif torolf valdis aslak borghild cnut dagfinn egil fridleif gudrun hakon ivarr jostein kolbjorn leidolf'''),
    'surn': w('''hrafnsson ulfsdottir grimsson skarnsdottir bjornsson thorsdottir eriksson halvardsson sigurdsson olafsdottir
      ragnarsson frostbane wolfsbane ironhand bonecleaver stormcaller coldmoon greywake hoarfrost snowmane ravenbrand
      longfang blackpelt redmaw whitetooth hollowhowl moonwalker deepsnow far-eyed'''.replace('far-eyed', 'faraway')),
    'forms': [(56, '', ['pre', '~suf']), (7, '', ['pre', '~mid', '~suf']), (8, 'p', ['given']), (12, 'p', ['given', 'surn']), (8, '', ['surn'])],
}

# ---------------------------------------------------------------------------------------------------- order
LEX['order'] = {
    'pre': w('''ash bright sil hallow vigil grey oath sun dawn bell lantern sabre pike rook steel ward pyre psalm candle lamp amber
      dusk gold iron morn star pale clear true fair grace holy kind lance mace noble plain raven shield spear sword
      temper vesper warden white wick chime cross dove font gleam hymn judge keen light mend nave pious quill rite sound
      tithe unity verge wick zeal brand cinder faith gospel hearth kneel litany matins nones prime sext tierce'''),
    'mid': w('a e o i en el or an is ar ul in'),
    'suf': w('''watch ward rest gate hold bridge field mere wick ford stead haven keep fall dale cross crest reach moor hill well
      stone tower holm march vale lea bury ham stow combe barrow chapel church garth hythe lock mount post'''),
    'given': w('''anselm beatrix cecily gideon sabine roland aldric benedict clara dunstan edith francis gertrude hilary ignatius
      josephine lambert magdalen norbert octavian perpetua quirin rosamund stephen theodric ursula valentin wilfred
      ysabel zachary agatha bertram cuthbert damian eleanor felix godric hildegard isidor jerome katherine lazarus
      margery nicholas osmund petronilla ralph scholastica thomas urban veronica walter'''),
    'surn': w('''marsh holloway thorne fairweather ashby brightwell candlewick dunmore everett fletcher goodrich harcourt
      ironmonger jessop kettleby lanterne mallory northam ormond pilgrim quill ridgeway sexton tallow upchurch verger
      whitcombe yeoman ainsworth bellringer chandler dalton evensong fisher garland hallett ingleby kirkby lamplighter
      mercer nightwatch oakes parish rector sandford tanner'''),
    'saint': w('''orsa:f brannoc:m ysolt:f cadoc:m elowen:f fergus:m gwenllian:f hereward:m ismay:f jorund:m keverne:f leofric:m
      morwenna:f nectan:m ogmund:f piran:m ruadan:m sidwell:f tudy:m ulfrida:f vitalis:m wystan:m yvette:f zosimus:m
      aldhelm:m bega:f cuthburga:f dubricius:m edburga:f frideswide:f guthlac:m hild:f ina:f julitta:f kenelm:m
      lioba:f mawgan:m neot:m osyth:f petroc:m radegund:f swithun:m teilo:m urith:f werburga:f wulfric:m'''),
    'forms': [(44, '', ['pre', '~suf']), (28, 's', ['saint']), (10, 'p', ['given', 'surn']), (12, '', ['surn'])],
}

# ---------------------------------------------------------------------------------------------------- folk
LEX['folk'] = {
    'pre': w('''ash bar brad brim cal cress dun elm fair glen hart hob ing kirk lang marl nether oak pen quarn red stan tun upper
      wether yar alder bram cole dale eden fen gilly hay ivy jun kel lark mill nor owl plum quill rush sedge thorn
      under vale wren yew appel barley clover dove egret flax gorse heron iris jay kite linden meadow nettle orchard
      poppy rye sorrel teasel uffa violet willow yarrow acre bean corn dill emmer fig hop lentil mallow oat pear
      rowan sage thyme vetch wheat'''),
    'mid': w('a e o i en el er an is ing ley ing'),
    'suf': w('''ford ham wick mere by ton field worth bury stow combe thorpe ley wold well dale burn bridge brook cot croft
      den fold gate green hurst land lea marsh mouth ness pool shaw stead thwaite wood worthy hythe holme barrow
      borough minster cross end hill hollow'''),
    'given': w('''albert annis barnaby bess clement daisy edmund edith fenna gilbert hannah isolda jasper kit lettice martha
      nell osric peg quentin robin sybil tom una vera wat yolanda alis bartle cecily dickon emma frances giles
      hob ivy joan kate lucy maud ned olive percy rose simon tess ursa will aldous bran cob dilly elsie fulk'''),
    'surn': w('''ashdown baker carter dyer eaton fuller gardener hayward ingram joiner knight lister miller nash ostler palmer
      quick reeve smith tanner underwood vickers wainwright yates abbot brewer cooper draper fisher glover hooper
      jarvis keeper lambert mason newman oliver potter rider shepherd turner upton walker'''),
    'forms': [(86, '', ['pre', '~suf']), (10, 'p', ['given', 'surn'])],
}

# ---------------------------------------------------------------------------------------------------- dead
LEX['dead'] = {
    'pre': w('''kar thul ossa mor ven hex ull zor kal dur nek vul rha sol bha cha dra eth gul hur ith jar kel lor mol nur oth pha
      qua rak sul tha uth vor wul xer yth zul azh bel cor dru eld fen gor hul ish jor kuth lil mur nox ond pal ruk sev
      tor ulm vash wen yor zen aeg bryn cael dun erd fyn gwyr hyl ildr jhul kyr lhor myr nyl orv pyr ryl syl tyr ulv
      vyr wyl'''),
    'mid': w('a e o i u ae ou ia ei or ar ul ath eth'),
    'suf': w('''reth mar oth uun aeth ruun vash drel zul koth mir thun gorn wyr dess ak ul on ir esh um an eth ur oll ix os
      ath ael orn uul zen kai mere gast morn kar'''),
    'given': w('''aldous marcus octavian severin tiberius ulrich valens wendel xanthe ysmay zerah abelard bertold cyprian
      dunstable egbert fenwick godwin helmer ingolf josse kieran lambert modred nevin orrin pelham quade raimund
      sigmund tancred uther vortigern wystan yorick zeno adela brisa cerys drusilla elfrida fausta gisela hedda
      irmin jonet kelda lorna maeve nesta odile petra quilla rhona sabra thessaly ula vesna wenna yolande zita'''),
    'surn': w('''venn harrow crale morrow blackthorn coldwell dunmore ewart farrier gaunt hollow ironbridge jarrow kell lorne
      mourne nethercott oldcastle pale quirke ravenscar stillwater thornby undertow vail wintermoor yewdale ashdown
      bleak cairn dreary elder fallow grave hallow idle jewel knell lament mortimer nadir ossian penhallow ruin
      sable tarn unwin vesper wraith'''),
    'forms': [(34, 'p', ['given', 'surn']), (12, 'p', ['given']), (12, 'p', ['surn']), (34, '', ['pre', '~suf']), (8, '', ['pre', '~mid', '~suf'])],
}

# ---------------------------------------------------------------------------------------------------- wild
LEX['wild'] = {
    'pre': w('''weep gloam wisp moss raven hag sorrow pale silver mist thorn hollow grim lone whisper dusk elder fen bracken
      adder bat bog bright cinder dim ember fern frost gaunt hawk heron kestrel lichen lark marsh mire nightshade
      owl pine quiet root rue shade sleet stag toad vine wolf yew ash birch cairn dew elm fir gorse holly ivy juniper
      knot larch maple oak plover rook sedge tern vole willow wren wryn hush lull murk dank'''),
    'mid': w('a e o i en el er an is ing'),
    'suf': w('''moor mere wood brake tarn dell hollow root stone fen mire wold weald holt shaw glade copse clough combe gill
      fell scar crag cleft hush bourne burn leap rill sike pool ditch den slade reach heath hurst knoll barrow
      carr gorge ghyll'''),
    'given': w('''ulla ketil old-tam brannoc elva gorm hesper isen jory kerrow lunn maren nuala orla padrig quill rhosyn
      senna tegan urien vell wenna yarrow zephyr aran bryn cadi derwen elin fion gwyn heledd ianto jenna
      keir llew mabon nerys owain pryce rhys sian trefor ynys'''.replace('old-tam', 'tamsin')),
    'surn': w('''greywether harefoot mossback nightjar owlsight ravenwing sloefoot thistledown willowmere'''),
    'forms': [(88, '', ['pre', '~suf']), (12, 'p', ['given'])],
}

# ---------------------------------------------------------------------------------------------------- forge
LEX['forge'] = {
    'pre': w('''ember cinder slag anvil coal iron brand ash flint tin brass bronze char  hammer ingot kiln
      lode ore pig quench rivet scoria smelt soot spark tuyere vent weld wrought zinc billet bloom cast die flux gear
      hearth lathe mold nail plate rolled shank temper vise wire yoke blast cog drift flare glow'''),
    'mid': w('a e o i en el or an is ar ul ing'),
    'suf': w('''hearth cross mouth works hall yard row gate moor drift hold shaft pit stack vent reach deep run lock bank
      field heap ridge mill bridge wharf fall stone ham ton well hollow burn rock dale ness tun'''),
    'given': w('''kethra cormac pellam brannock dorrit ember flint garrick hob ironside jonas kettle lorcan magda nolan orrel
      pike quarrel rudd sorley tolliver ursel vulcan wicklow yardley amos burl cinda dunnock edda fenner goff hale
      ingot jago kiln lamar mabel nell oakum peat riva slade tarn unwin vance wick'''),
    'surn': w('''blackiron ashmoor brasswell coalgate emberly forgeson furnace ironsides kilnworth lodestone moulder
      nailer ovenden pickering quenchley rivetter smelter tinsley underhill vulcan weldon yokefield anvilton
      brandish cindermere dross emberson flintlock goldsmith hammerton'''),
    'forms': [(66, '', ['pre', '~suf']), (16, 'p', ['given', 'surn']), (10, '', ['surn'])],
}

# unfortunate words: a proper noun that contains one of SUBSTR, or has a word equal to one of WORD, is thrown away.
BLOCK_SUBSTR = w('''nigg niga fuck shit cunt kike spic chink paki wank twat slut whor anus dildo penis vagin porn pedo rapist nazi hitler
  kkk coon gook dyke fagg tranny retard bitch bastard piss cock-sucker jizz semen scrot orgasm erect boob nipple genital
  rectum lesbo homo negro jew-boy raghead sambo wetback cracker honky''')
BLOCK_WORD = w('''ass tit tits cum sex fag gay cock dick rape anal anus butt crap damn dung hell piss poo pee turd arse bum prick
  slag spaz mong nazi sod wop hore gimp coon jap kyke''')


# ---------------------------------------------------------------------------------------------------- additions
def more(c, key, text):
    LEX[c][key] = LEX[c][key] + w(text)


more('pack', 'pre', 'hvit rok sno kul eik ask bork gjall helg hjalm hund kraft lang mjol nidh olv rimr skarp stor svart tall ulfr vigg yrs orn dvol aurr bran kveld')
more('pack', 'suf', 'vang vatn sund tind topp dalr bol land lag rygg skard hamn borg vin vag lid bakk lokk mork stein')
more('pack', 'given', 'arnbjorn bera dis eydis fjolnir geir halfdan ingrith ljot mjoll orm ranveig skuld tora ulfar vagn yngvild alf bard eldrid gisli hlif jorund kjartan leiknir')
more('pack', 'surn', 'arnesson haraldsson ketilsdottir leifsson magnusson njalsson oddsson ragnvaldsson sveinsson torfinnsson ulfsson vikingsson hallsson skullsplitter oathbreaker winterborn')
more('folk', 'pre', 'ayl brom chel eg fal gran hax hol kes lyn mer nor ox pad rad sal tad wal barn chip dan eston fox gos hamp jar kent lud mal nun osg pip rip sel til ull vin wex yel ark bex cam dod')
more('folk', 'suf', 'stoke leigh wich ingham chester sey ey sted holt wardine hampton cote stock bourne combe ing')
more('folk', 'given', 'amice brock cuthbert drew elric flora gawain hilda isabel jory kenelm lowen mabel nan odo pol rafe sib tib ula vyvyan wilmot yvain')
more('folk', 'surn', 'ashworth bowman cartwright dray eldridge farmer goodwin hobbs ironside jessop kemp lacey marlow nokes orchard pound quinn rudge sadler thatcher')
more('dead', 'pre', 'aur bael cyth dorn ehr fael ghul hael iir jax kaal lyth maal nael oen paal qor raal saal thaal uur vaal waal xael yael zaal ghast morr skul vael nyx')
more('dead', 'suf', 'thar gul dren mok vor lis rax tum yth ras kul uur noth ael shul')
more('dead', 'given', 'amarant barnabas casimir drogo ezekiel faustus gerontius hieronymus ignatz jethro klaus ludovic malachi nimrod obadiah philemon quintus rhodri silas thaddeus ursino valerian wolfram')
more('dead', 'surn', 'ashmore bellweather coldharbour drearwater evenfall farewell greyfriar harbinger ironmonger jawbone kingsgrave lichgate mournful nightsoil ossory pallbearer quietus rotherwood skelton tombs')
more('wild', 'pre', 'alder bramble bryony cobweb crow daw dock fawn flint furze harrow hemlock hob lichen moth newt otter pike quail reed sallow sloe snipe stoat swift thistle vetch weasel wick yarrow bleak cold dread lost')
more('wild', 'suf', 'brae clint dene edge ey flow gap haugh knowe loch mosse pike rigg slack stank syke thorn wath wick wood field spring ring')
more('wild', 'given', 'ambrose bridie colm dilys eluned fintan garan hedd idris jago kyle llwyd myrddin neve osian peredur rhian seren talfryn uther vaughan wynn')
more('wild', 'surn', 'ashenvale brackenglade brookmoor craggs dewfall fernhollow gladewood hartmere ivywell jaywick kestrelmoor larkspur mistlow nettlebed oakenshaw peatwater quillon ravenscar stagfield thornwell')
more('forge', 'pre', 'anthra bolt brazier burn clank coke cupel dross elbow fuse gantry grate grind hasp lug nib pipe puddle rasp scrap sluice smith sprocket stoke strap tong tool trough tread wedge pitch rust tallow')
more('forge', 'suf', 'foot lode ford grove haven ing mere place rake seam stack tail town wick worth yard hill field ridge')
more('forge', 'given', 'amos burl cinda dunnock edda fenner goff hale jago lamar mabel nell oakum peat riva slade tarn unwin vance wick adder bram carrow dolan eben fargo gunn hobart ivor jarrow')
more('forge', 'surn', 'anvilsmith bellowes cokeworth drossman emberglow furnaceman grindle hammerlock ironbound jackhammer kilnman leadbetter metcalf nutting oakenfold pitman quenchwell rivetson smeltworth toolmaker underfoot')
more('order', 'pre', 'alms beacon cantor cloister creed deacon eve flame gable kirk lector lych mantle nimbus parapet pew relic tabard turret vest anchor banner chalice dagger flail halberd mitre')
more('order', 'suf', 'sted thorpe heath brook ridge well cliff lock sea wood field barn row green end')
more('order', 'given', 'ambrose brendan clothilde droctan eadgyth fabian gilbert helena innocent jacoba kilian leonor martin norah oswald prudence quintin rhys sibyl tobias uriel viviane wulfstan')
more('order', 'surn', 'abbotsford blessing candler deane eastwood faithfull gracewell halliday inkpen jordan keble lovell meek nunn oldfield penn rowe shriver tudor')
more('house', 'pre', 'amar bael cris dorn elis fenn gisel hort iser jorn kest lund marn nael oris pell rask sela tolm uriel vask wold')
more('house', 'suf', 'brand cliff dread feld glen hall lock mire noir pike rose sable thorn vein wyck')

more('wild', 'pre', 'aspen bane bark beck blight bone bud burr cress dapple dawn drizzle drift ebb frond gale glen hail haze husk lamb moor oat peat pelt pod rime rook sap shard snow sprig stem sun tuft twig vale wane wax withy')
more('wild', 'suf', 'bank beck brook bush cleave copse down dyke fold gale garth hame hay hope lund meer neuk ness rise sand scar sea slope stead strand vale wash')
more('wild', 'given', 'aled bethan cai deryn efa ffion glyn haf iolo lleu mair nia olwen pwyll rhydian sioned tomos urdd')
more('forge', 'pre', 'adit auger awl bar bellows blade bore bucket cable chain chisel coil crank drill file flange gauge hook joint knob ladle lever link mallet nut pin plug pump rod rope saw screw spade spike stud tank tap tube valve wheel')
more('forge', 'suf', 'bar beam bolt cast chain coal drift gap gear lane lever loop pipe pool post press rail rest side slope spur tank track wall way')
more('forge', 'given', 'abel bard cade dacey eames ferris garth hayes iona jory kemp lyle moss nash otis pym roan stu todd urie val wren yates zeke')
more('forge', 'surn', 'ashdale blackwell cleaver dunworth emberley fitter gantry harrowgate ironwood jig keystone ledger millstone nailsworth oilman pinchbeck ratchet steelyard tinker utley')

# words that read badly once fused (tool-shop names for the forges, odd bits of Latin and Norse)
PRUNE = {
    'folk': {'pre': w('bean corn dill emmer fig lentil mallow oat pear sage thyme vetch wheat flax iris jay kite linden nettle orchard poppy rye sorrel teasel uffa violet clover egret appel plum rush quarn yarrow hay ivy jun'), 'suf': w('worthy hythe wold')},
    'dead': {'pre': w('kaal maal paal raal saal thaal vaal waal zaal uur aeg xael yael'), 'suf': w('uun ruun uul uur ael thun')},
    'wild': {'pre': w('wryn')},
    'forge': {'pre': w('adit elbow lathe bucket cable chain coil file gauge hook knob ladle link nut pin plug pump rod rope saw screw spade stud tank tap tube valve wheel tong tool trough tread wedge strap sprocket bolt brazier grate nib pipe'),
              'suf': w('gear chain pipe loop post tank lever lane'), 'mid': w('ing un')},
    'order': {'pre': w('zeal holy tierce sext nones prime matins litany kneel gospel pew halberd hymn nave vest lych nimbus tabard turret mantle parapet flail dagger cantor deacon lector mitre banner relic parapet chaplain lamp pike sabre mace')},
    'pack': {'pre': w('aurr'), 'mid': w('um on ing')},
    'house': {'pre': w('mourn crim'), 'mid': w('un on')},
}
for _c, _drop in PRUNE.items():
    for _k, _words in _drop.items():
        LEX[_c][_k] = [x for x in LEX[_c][_k] if x not in set(_words)]
for _c in LEX:
    for _k, _v in list(LEX[_c].items()):
        if _k != 'forms':
            LEX[_c][_k] = list(dict.fromkeys(_v))

more('folk', 'pre', 'aln ames bax bolt chad dar dray fen gar hale ket lam mar nes orm pen rud stow tan urn wic yat ald ben cad dun eld fin gil har kil lan mor ned pol ros sam ted wyn bar coll hen mill nor ox wy bright cold east fair fox grey high long new north old red south white west black green dun')
more('folk', 'suf', 'by thwaite ton wick worth ham ford stow bury ley field mere dale combe thorpe croft cote hurst')
more('wild', 'pre', 'bleak crook damp eld gnarl hoar knurl lank moil pine rank scrub tarn wold')
more('dead', 'pre', 'ashk bhal dzor ekh frul gryn hesh ilx jhor khes ludr mhor nesh orzh phel rhesh shul thorn urhk vhel wyrm xhul yrnk')
more('dead', 'suf', 'nesh thal rhun dros mor eth zhul kesh vael orn')

for _c in LEX:
    for _k, _v in list(LEX[_c].items()):
        if _k != 'forms':
            LEX[_c][_k] = list(dict.fromkeys(_v))


# ---------------------------------------------------------------------------------------------------- review pass (21/12/2026)
# whole words that must never come out of a join: slurs are above, here the words that echo a known fiction or are a real town
BLOCK_SUBSTR += w('cnut')
BLOCK_WORD += w('''ravenholm dunwich dunharrow cambridge lambridge innsmouth arkham whiterun winterhold winterfell riverrun stormwind neverwinter
  blackmoor ravenloft hogsmeade rivendell hobbiton mordor gondor rohan ravenscar silverymoon
  oxford bedford stafford bradford hertford watford stamford ashford hereford chelmsford guildford salford romford wexford waterford
  lichfield whitby grimsby derby selby ipswich norwich sandwich greenwich harwich warwick berwick alnwick hartlepool liverpool blackpool
  poole southampton northampton brampton hampton wolverhampton kingston preston boston easton weston bolton clifton milton newton norton
  taunton wellington warrington darlington huntington hamilton stockton brighton burton chorley burnley whitley bromley barnsley wembley
  berkeley keighley shipley ripley henley bexley crawley dudley stanley hartley westbury salisbury canterbury shrewsbury glastonbury
  aylesbury tewkesbury malmesbury newbury wednesbury amesbury avebury sudbury banbury doncaster lancaster tadcaster gloucester worcester
  leicester exeter chester dorchester rochester colchester winchester manchester chichester lymington ludlow bakewell stratford
  hartford hereford ashton ashbourne barnet bicester bideford dartford deptford ealing enfield epping fulham gillingham grantham halifax
  harrogate hastings hexham horsham hounslow huddersfield hull ilkley kendal lewes lincoln luton maldon margate morpeth nantwich
  newport oldham ormskirk oswestry penrith plymouth reading redditch rotherham rugby runcorn rye scunthorpe slough solihull stockport
  stroud sunderland swindon tamworth telford thetford tiverton torquay totnes truro wakefield walsall wigan windsor woking wrexham yeovil york''')

_PRUNE2 = {
    # tool-shop and trade words that read as a shop sign once joined (Ironing, Underfoot, Toolmaker, Smithtown, Cinderplace, Rolled)
    'forge': {'pre': w('awl pig rolled bar rasp'), 'suf': w('ing foot place town tail bolt'),
              'surn': w('underfoot toolmaker bellowes nailer rivetter smelter furnace drossman furnaceman jackhammer nutting pitman jig ledger oilman ratchet tinker fitter gantry moulder grindle harrowgate underhill')},
    # words that are not English place words (Chipby, Dangate, Cadey, Holing)
    'folk': {'pre': w('chip dan cad hol bolt'), 'suf': w('ing ey')},
    # one word in the names of too many places
    'order': {'pre': w('raven white')},
    'wild': {'pre': w('raven harrow')},
    'dead': {'surn': w('harrow')},
    'pack': {'given': w('cnut')},
}
for _c, _drop in _PRUNE2.items():
    for _k, _words in _drop.items():
        LEX[_c][_k] = [x for x in LEX[_c][_k] if x not in set(_words)]

# second reading of 150 names per culture: what still read badly is dropped, and the forge, the dead and the wild get fresh stock
_PRUNE3 = {
    'pack': {'pre': w('rimr harr vigg yngv agn ake ulr magn gor orn'), 'suf': w('lokk mork'), 'given': w('loki mord ljot')},
    'order': {'pre': w('sword judge sound creed tithe pew'), 'suf': w('sted chapel church lock post'), 'surn': w('parish sexton rector verger tudor nightwatch')},
    'folk': {'pre': w('ayl eg hax hol kes lyn pad rad tad nun osg pip rip ull til dod bex ark aln ames bax chad dray ket lam nes orm rud tan urn wic yat ald kil lan ned pol sam ted fal gos jar mal sal vin yel cam brom chel hamp wal'),
             'suf': w('sted wardine ey')},
    'wild': {'pre': w('lamb sap bat bud pod stem sprig tuft twig husk hail rue oat lost'), 'suf': w('rise wash neuk knowe hame')},
    'dead': {'pre': w('bha cha rha pha jhor jhul mhor dzor ekh khes xhul xer qua ghast ghul iir ludr ildr hyl gwyr nyl orv myr ryl'), 'suf': w('uun ruun iir zhul')},
}
for _c, _drop in _PRUNE3.items():
    for _k, _words in _drop.items():
        LEX[_c][_k] = [x for x in LEX[_c][_k] if x not in set(_words)]

more('dead', 'pre', 'tarr sepul umbra mort lethe erev stygi thanat necr cyne moros umber velar ossi tenebr morn grav cairn barrow ashen hollow wraith pall bier shroud bone dirge')
more('dead', 'suf', 'um us is ia on ae ion ara ene oth')

LEX['forge']['pre'] = w('''ember cinder slag anvil coal iron brand ash flint tin brass bronze char hammer ingot kiln lode ore quench rivet scoria smelt soot
  spark vent blast drift flare glow temper bloom hearth steel copper lead zinc cobalt nickel pewter solder anneal bellows smoke blaze
  molten sear scorch tinder kindle clinker sinter fume steam cauldron red black dross pyre coke cupel ruddy ashen sulph gild forge
  burnt scald tallow pitch tar oil crag cliff mount deep dark old grim gaunt''')
LEX['forge']['suf'] = w('''hearth cross mouth works hall yard row gate moor drift hold shaft pit stack vent reach deep run lock bank field heap ridge mill
  bridge wharf fall stone ham ton well hollow burn rock dale ness tun ford wick thorpe worth garth crag cliff mere shaw fell scar combe
  brook cairn mount stoke bury holm wold wood heath pike furnace smithy''')
LEX['forge']['surn'] = [x for x in LEX['forge']['surn'] if x not in set(w('furnace jig ledger'))]
more('forge', 'pre', 'chimney lantern glimmer gleam haze mantle cask keg grate')
for _c in LEX:
    for _k, _v in list(LEX[_c].items()):
        if _k != 'forms':
            LEX[_c][_k] = list(dict.fromkeys(_v))

# third reading: duplicates across cultures out, a few honest English and smithing words in
LEX['dead']['pre'] = [x for x in LEX['dead']['pre'] if x not in set(w('hollow cairn ashen umber velar'))]
LEX['forge']['pre'] = [x for x in LEX['forge']['pre'] if x not in set(w('forge gild grim gaunt dark old crag cliff mount deep ashen'))]
more('forge', 'pre', 'rust alloy scale sheen glint carbon magnet slake anthracite graphite lampblack bloomery')
more('folk', 'pre', 'beech birch bishop broad bush chalk cherry clay cotton crook deer drake dry duck eagle east hazel holly lime lower middle moss over pond reed salt sand sheep stock swan town wool abbot')
for _c in LEX:
    for _k, _v in list(LEX[_c].items()):
        if _k != 'forms':
            LEX[_c][_k] = list(dict.fromkeys(_v))

# fourth reading (forge): hardware and duplicated trades out
LEX['forge']['suf'] = [x for x in LEX['forge']['suf'] if x not in set(w('furnace smithy'))]
LEX['forge']['pre'] = [x for x in LEX['forge']['pre'] if x not in set(w('keg cask mantle grate lantern chimney magnet oil'))]
LEX['forge']['surn'] = [x for x in LEX['forge']['surn'] if x not in set(w('kilnman metcalf keystone ironsides forgeson'))]
more('forge', 'pre', 'brick glass ochre salt lime clay rouge vermil cobble flag slab quarry')
for _c in LEX:
    for _k, _v in list(LEX[_c].items()):
        if _k != 'forms':
            LEX[_c][_k] = list(dict.fromkeys(_v))

# fifth reading
BLOCK_WORD += w('finland iceland poland holland scotland ireland england greenland thailand newfoundland')
LEX['folk']['pre'] = [x for x in LEX['folk']['pre'] if x != 'fin']
LEX['dead']['pre'] = [x for x in LEX['dead']['pre'] if x not in set(w('bone shroud bier pall dirge rhesh tarr'))]
LEX['wild']['suf'] = [x for x in LEX['wild']['suf'] if x not in set(w('ey stank'))]
more('forge', 'surn', 'ashby blaine coleman colliers dunstan garrow hartwell kettleby marlow nickell pardoe quarrell ravell sutcliffe thackwell varley wardell stoker bellman')
more('forge', 'given', 'ansel birgit corbin dacre edric gareth hugh isolt rolf tobias uther wendel')
for _c in LEX:
    for _k, _v in list(LEX[_c].items()):
        if _k != 'forms':
            LEX[_c][_k] = list(dict.fromkeys(_v))

# words that sat in three cultures at once
for _c, _k, _drop in (('order', 'pre', 'brand cinder'), ('house', 'suf', 'brand'), ('wild', 'suf', 'thorn'), ('dead', 'pre', 'thorn wraith'), ('folk', 'pre', 'thorn'), ('wild', 'pre', 'cinder')):
    LEX[_c][_k] = [x for x in LEX[_c][_k] if x not in set(w(_drop))]
LEX['dead']['pre'] = [x for x in LEX['dead']['pre'] if x not in set(w('thanat'))]
LEX['dead']['pre'] = [x for x in LEX['dead']['pre'] if x not in set(w('sepul'))]
