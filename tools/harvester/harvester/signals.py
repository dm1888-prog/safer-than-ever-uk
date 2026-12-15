"""Text signals: UK-ness, incident type, exclusions, recycled-clip markers.

Rules only (fast on CPU, auditable). Each function returns (score, reasons) so a
decision can always be explained.
"""
import json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
from . import paths as _paths
REPO_GAZ = _paths.GAZETTEER

EXTRA_PLACES = [l.strip() for l in (HERE / 'data' / 'uk_places.txt').read_text().splitlines() if l.strip() and not l.startswith('#')]

POLICE = r"""\b(Met Police|Metropolitan Police|Scotland Yard|City of London Police|British Transport Police|\bBTP\b|PSNI|Police Scotland|
National Crime Agency|\bNCA\b|\bCPS\b|Crown Prosecution Service|IOPC|Crown Court|Magistrates' Court|magistrates|Old Bailey|Sheriff Court|
High Court in Glasgow|High Court in Edinburgh|Procurator Fiscal|(Greater Manchester|West Midlands|West Yorkshire|South Yorkshire|North Yorkshire|
Merseyside|Lancashire|Cheshire|Cumbria|Northumbria|Durham|Cleveland|Humberside|Lincolnshire|Nottinghamshire|Derbyshire|Leicestershire|
Northamptonshire|Staffordshire|Warwickshire|West Mercia|Thames Valley|Hampshire|Sussex|Surrey|Kent|Essex|Hertfordshire|Bedfordshire|
Cambridgeshire|Norfolk|Suffolk|Avon and Somerset|Gloucestershire|Wiltshire|Dorset|Devon and Cornwall|Dyfed-Powys|Gwent|South Wales|
North Wales) (Police|Constabulary)|GMP|WMP|Avon & Somerset|Roads Policing|RPU|Traffic Cops|Police Community Support|PCSO|999|101 quoting|
Crimestoppers|police officers? (in|from) [A-Z])"""
POLICE_RX = re.compile(POLICE.replace('\n', ''), re.I)

UK_THINGS = re.compile(r"""\b(Tesco|Sainsbury'?s|Asda|Morrisons|Waitrose|Greggs|Primark|JD Sports|Boots|Superdrug|Co-op|Poundland|B&M|
Iceland store|Wetherspoons?|Spoons|Argos|Currys|Lidl|Aldi|Selfridges|Harrods|Westfield|TfL|the Tube|Tube station|Underground|Overground|
Elizabeth line|DLR|Oyster|National Rail|Northern Rail|Avanti|ScotRail|Network Rail|M25|M1|M6|M60|M62|M4|M5|M8|A&E|NHS|council estate|
council|Boris bike|Lime bike|Deliveroo|Just Eat|chippy|off-licence|offie|bookies|pub|high street|quid|mph|motorway|dual carriageway|
roundabout|zebra crossing|\d+ ?mph|lorry|HGV|petrol station|car park|estate agent|Kebab shop|corner shop|GCSE|sixth form|Premier League|Manchester United|Man Utd|Man United|Man City|Celtic|Rangers|Arsenal|Spurs|Chelsea fans|West Ham|Millwall|Leeds United|Newcastle United|Aston Villa|Wolves|Everton fans|Liverpool fans|Hibs|Hearts fans|SIA|security guard|bobbies)\b""".replace('\n', ''), re.I)

UK_SLANG = re.compile(r"""\b(innit|bruv|blud|fam|mandem|roadman|bossman|geezer|bloke|lads?|fella|mate|bloody|knackered|gutted|
old bill|feds|scrote|scrotes|chav|yobs?|thugs?|nicked|nicking|mugged|shoplifters?|bin|pavement|motorbike|moped|e-?scooter|fly-?tipp\w+|
balaclava|arrested on suspicion|on suspicion of|remanded in custody|appeal for witnesses|quote crime reference|anyone with information)\b""".replace('\n', ''), re.I)

PLATE = re.compile(r'\b[A-Z]{2}[0-9]{2}\s?[A-Z]{3}\b')
POUNDS = re.compile(r'£\s?\d')
UK_WORDS = re.compile(r'\b(UK|U\.K\.|Britain|British|England|English|Scottish|Welsh|Wales|Scotland|Northern Ireland|Brit|Brits|GB|🇬🇧|🏴󠁧󠁢󠁥󠁮󠁧󠁿)\b|🇬🇧', re.I)

FOREIGN = re.compile(r"""\b(NYPD|LAPD|CHP|FBI|ICE agents?|ICE|sheriff'?s?( deput(y|ies))?|county jail|state trooper|troopers?|
Border Patrol|Homeland Security|Thailand|Thai police|Pattaya|Phuket|Bangkok|Marbella|Costa del Sol|Tenerife|Benidorm|Bali|Dubai police|DHS|Garda\w*|Gardaí|RCMP|Mountie|gendarmerie|Polizei|policía|polizia|
Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia USA|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|
Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|
New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|
Utah|Vermont|Virginia|Washington DC|D\.C\.|West Virginia|Wisconsin|Wyoming|Chicago|Philadelphia|Houston|Dallas|Atlanta|Miami|Seattle|
Portland|Detroit|Baltimore|Memphis|Milwaukee|Minneapolis|Phoenix|Las Vegas|Los Angeles|San Francisco|Brooklyn|Bronx|Manhattan|Queens|
Oakland|Denver|Boston|Nashville|New Orleans|Cleveland Ohio|America|American|USA|U\.S\.|United States|Canada|Toronto|Ontario|Vancouver|
Australia|Australian|Sydney|Melbourne|Brisbane|Queensland|New Zealand|Auckland|India|Indian|Delhi|Mumbai|Pakistan|Lahore|Karachi|Nigeria|
Lagos|Kenya|South Africa|Johannesburg|Ireland|Irish|Dublin|Cork|Paris|France|French|Germany|German|Berlin|Spain|Spanish|Madrid|Barcelona|
Italy|Italian|Rome|Milan|Netherlands|Dutch|Amsterdam|Belgium|Brussels|Sweden|Stockholm|Norway|Denmark|Poland|Russia|Russian|Ukraine|
Ukrainian|Israel|Gaza|Iran|Turkey|Istanbul|Dubai|UAE|Brazil|Mexico|Mexican|Colombia|Argentina|China|Chinese|Hong Kong|Japan|Korea|
Philippines|Indonesia|Thailand|Bangkok|Vietnam|Malaysia|Serbia|Peru|Chile|Venezuela|Cuba|Jamaica|Haiti|Hawaii|Kuwait|Saudi|Qatar|Iraq|Syria|Lebanon|Egypt|Morocco|Algeria|Tunisia|Libya|Sudan|Ethiopia|Somalia|Ghana|Uganda|Tanzania|Zimbabwe|Congo|Afghanistan|Bangladesh|Sri Lanka|Nepal|Taiwan|Singapore|Portugal|Greece|Athens|Austria|Vienna|Switzerland|Zurich|Hungary|Romania|Bulgaria|Czech|Prague|Slovakia|Croatia|Finland|Helsinki|Estonia|Latvia|Lithuania|Belarus|Georgia|Armenia|Azerbaijan|Kazakhstan|Medell[ií]n|Bayelsa|Anambra|Kogi|Enugu|Kaduna|Rivers State|Delta State|Edo State|Imo State|EFCC|Petroleum Minister|Bogot[aá]|Colombian|Osun|Abuja|Ibadan|Kano|Bondi|Sydney|Perth Australia|Auckland|Wellington NZ|Nashville|Austin|San Antonio|Fort Worth|Jacksonville|Charlotte|Indianapolis|Columbus|Louisville|Tampa|Orlando|Sacramento|San Diego|San Jose|Tucson|Albuquerque|Kansas City|St\. Louis|Pittsburgh|Cincinnati|Raleigh|Richmond Virginia|Salt Lake|Anchorage|Honolulu|Puerto Rico|Bahamas|km/h|kph)\b""".replace('\n', ''), re.I)
DOLLARS = re.compile(r'\$\s?\d')
US_SPELL = re.compile(r'\b(cops?|bodycam|precinct|felony|misdemeanor|DUI|freeway|interstate|sidewalk|parking lot|gas station|apartment complex|homicide detectives?)\b', re.I)

INCIDENT_STRONG = re.compile(r"""\b(stab(bed|bing|bings|s|ber|bers)?\b|knife|knives|machete|zombie knife|blade|bladed|shoot\w*|shot|gunman|gunfire|firearms?|
murder\w*|manslaughter|killed|robber\w*|robbed|mugg\w*|snatch\w*|thie(f|ves)|theft|stolen|steal\w*|shoplift\w*|burglar\w*|burgled|
looting|looters?|ram[- ]?raid\w*|carjack\w*|assault\w*|attack\w*|punch\w*|kick\w*|beat(en|ing)?|brawl\w*|fight\w*|scuffle\w*|
riot\w*|disorder|affray|violent|violence|arson\w*|fire[- ]?bomb\w*|petrol bomb|acid attack|vandal\w*|criminal damage|smash\w*|
hit[- ]and[- ]run|road rage|dangerous driving|drink[- ]driv\w*|drug[- ]driv\w*|crash\w*|collision|near[- ]miss|wrong way|
police chase|pursuit|fled|fleeing|failed to stop|tasered|taser|arrest\w*|detained|handcuff\w*|raid\w*|cannabis farm|drugs? (bust|raid|deal\w*)|
county lines|dealer|grooming gang|kidnap\w*|abduct\w*|hostage|terror\w*|bomb|explosion|wanted|manhunt|CCTV|dashcam|dash cam|bodycam|
body[- ]worn|helmet cam|caught on camera|footage|jailed|sentenced|convicted|charged|pleaded guilty|antisocial|anti-social|intimidat\w*|
harass\w*|threaten\w*|abuse\w*|racially aggravated|hate crime|e-?bike thieves|phone thie\w*|fare dodg\w*|trespass\w*|stalk\w*|
mob|gang|yobs?|thugs?|chased|confronted|ambush\w*|rampage|lawless\w*|chaos|chaotic|carnage|scenes)\b""".replace('\n', ''), re.I)
ROAD = re.compile(r'\b(dashcam|dash cam|helmet cam|crash\w*|collision|near[- ]miss|wrong way|overtak\w*|tailgat\w*|close pass|red light|lorry|HGV|motorway|speeding|mph|cyclist|pedestrian|road rage|dangerous driving|drink[- ]driv\w*|failed to stop|pursuit)\b', re.I)

NONINCIDENT = re.compile(r"""\b(parking (warden|ticket|fine)|PCN|disabled bay|alcohol licen[cs]e|licensing (committee|hearing)|released early|early release|from prison early|tenants|landlords?|social housing|residents (say|fear|claim)|concerns (raised|uncovered)|council (says|plans)|recruit\w*|join (us|our|the team)|we'?re hiring|careers?|apply now|open day|vacanc\w*|charity|fundrais\w*|
volunteer\w*|christmas (jumper|lights|market|tree)|carol (service|concert|singing)|carols|santa|panto|quiz|podcast|interview with|in conversation|live stream|livestream|
webinar|trailer|episode|season \d|documentary|full episode|film|movie|GTA|video game|gameplay|fortnite|minecraft|anime|music video|
official video|lyrics|unboxing|tutorial|how to|recipe|weather forecast|forecast|storm \w+ |snow|cute|puppy|kitten|police dogs? (training|retire\w*)|
retirement|award\w* ceremony|graduat\w*|passing out|parade|remembrance|poppy|tribute|celebrat\w*|anniversary|commemorat\w*|
goal|highlights|match|football|premier league|cricket|rugby|boxing match|UFC|wrestling|budget|election|debate|PMQs|prime minister's questions|
speech|press conference|briefing|explainer|analysis|opinion|reaction|reacts|prank|skit|comedy|satire|parody|roleplay|ai[- ]generated|AI video|
deepfake|simulation|reenactment|re-enactment|drill (music|video)|training exercise|exercise|inquiry|awareness|prevention|calendar|did you know|top tips|tips (on|for)|advice|campaign|watch live|live:|summit|G20|NATO|cyber[- ]?attack\w*|hybrid|AI models?|artificial intelligence|emmerdale|eastenders|coronation street|hollyoaks|corrie|goanimate|cartoon|animation|anime|soap|spacewalk|satellite|rocket|volcano|earthquake|funeral|tribute|memorial|vigil|one year on|year on|petition|interview|reacts?|commentary|review|preview|podcast|boxing match|boxer|heavyweight|fight night|fight scene|sparring|MMA|UFC|WWE|video game|gaming|pokemon card|sale|discount|giveaway|promo|free bets?|acca|odds|bookmaker|customers enjoyed|subscribe|full video|livestream)\b""".replace('\n', ''), re.I)

GORE = re.compile(r'\b(gore|nsfl|nsfw|beheading|beheaded|decapitat\w*|dismember\w*|mutilat\w*|execution|corpse|dead body|bodies|graphic (video|footage|content)|brains|blood everywhere|porn\w*|onlyfans|nude|naked|sex tape|MDNI|minors dni|18\+|21\+|graped|kink\w*|lewd|puss(y|ies)|horny)\b', re.I)
CHILD = re.compile(r'\b(child|children|kid|kids|toddler|baby|infant|schoolgirl|schoolboy|school girl|school boy|pupils?|year \d+ (girl|boy|pupil)|(boy|girl),? (aged )?(\d|1[0-5])\b|(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen)[- ]years?[- ]old (boy|girl|child|son|daughter)|teenage girl|young girl|little girl|little boy)\b', re.I)
SEXUAL = re.compile(r'\b(rape\w*|raping|sexual(ly)? (abuse|exploitation|offen[cs]es?)|drug-facilitated|drugging and rap\w*|paedophile\w*|pedophile\w*|child abuse|sexual(ly)? assault\w*|sex attack|indecent\w*|upskirt\w*|voyeur\w*|groped|groping|flash\w* (at|her)|exposed himself|indecent exposure)\b', re.I)

# Go-live gate: vigilantism / 'hunter' sting content is never auto-accepted (docs/HARVESTER_JUDGE.md, check 5).
VIGILANTE = re.compile(r"\b(vigilantes?|vigilantism|paedophile hunters?|pedophile hunters?|predator hunters?|child predator catchers?|"
                       r"(online )?(groomer|paedo|pedo|predator) (hunt\w*|stings?|catchers?|busters?)|citizens?'? arrest|"
                       r"took the law into (their|his|her) own hands|mob justice|street justice|exposed (a |the )?(paedo|predator|groomer)s?)\b", re.I)

RECYCLED = re.compile(r"""\b(throwback|flashback|resurfac\w*|years? ago|on this day|#OnThisDay|old (video|footage|clip)|from (19|20)\d\d|back in (19|20)\d\d|
in (19[5-9]\d|200\d|201\d|202[0-4])\b|\b(19[5-9]\d|200\d|201\d|202[0-4]) (footage|video|clip|riots?)|archive footage|remember when|years later|case\s*(no\.?|#|file)?\s*\d{2,4}\b|cold case|true crime|crime stories|case files?)""".replace('\n', ''), re.I)


def _load_places():
    places = set(EXTRA_PLACES)
    try:
        places |= set(json.loads(REPO_GAZ.read_text()))
    except Exception:
        pass
    # Ambiguous names that are common words or big foreign cities; need a second UK signal.
    weak = {'Reading', 'Bath', 'Boston', 'Perth', 'Hamilton', 'Newport', 'Barry', 'Burton', 'Bury', 'Kent', 'Durham', 'Cleveland',
            'Wells', 'Wick', 'March', 'Ely', 'Deal', 'Rye', 'Ware', 'Hyde', 'Arnold', 'Louth', 'Walker', 'Washington', 'Kensington',
            'Richmond', 'Kingston', 'Stratford', 'Victoria', 'London Bridge', 'Weston', 'Falls Road', 'Walton', 'Rugby', 'Grays',
            'Derby', 'Lincoln', 'Chester', 'Lancaster', 'Bangor', 'Dover', 'Manchester', 'Birmingham', 'Cambridge', 'Oxford', 'York',
            'Plymouth', 'Worcester', 'Exeter', 'Halifax', 'Sutton', 'Hayes', 'Hendon', 'Barnet', 'Harrow', 'Easton', 'Ashford',
            'Stockton', 'Peterborough', 'Gloucester', 'Windsor', 'Brighton', 'Portland', 'Salisbury', 'Hastings', 'Waterloo',
            'Camden', 'Westminster', 'Greenwich', 'Paddington', 'Chelsea', 'Hull', 'Aston', 'Beeston', 'Armley', 'Moseley', 'Falkirk',
            'Leek', 'Stamford', 'Newark', 'Northfield', 'Norwood', 'Acton', 'Everton', 'Anfield', 'Southgate', 'Hamilton', 'Speke', 'Crosby',
            'Charlton', 'Highbury', 'Wembley', 'Ely', 'Henley', 'Royston', 'Morley', 'Eccles', 'Pilton', 'Tring', 'Thame', 'Hythe', 'Calne', 'Bude',
            'Leith', 'Kirkby', 'Penge', 'Wapping', 'Welling', 'Stepney', 'Poplar', 'Brent', 'Merton', 'Sutton', 'Bromley', 'Enfield', 'Ealing'}
    strong = sorted(places - weak, key=len, reverse=True)
    weak = sorted(places & weak, key=len, reverse=True)
    return strong, weak


STRONG_PLACES, WEAK_PLACES = _load_places()
_STRONG_RX = re.compile(r'\b(' + '|'.join(re.escape(p) for p in STRONG_PLACES) + r')\b', re.I)
_WEAK_RX = re.compile(r'\b(' + '|'.join(re.escape(p) for p in WEAK_PLACES) + r')\b')

UK_LOC = re.compile(r'\b(UK|United Kingdom|England|Scotland|Wales|Northern Ireland|Britain|GB|London|Manchester|Birmingham|Leeds|Liverpool|Glasgow|Edinburgh|Cardiff|Belfast|Bristol|Sheffield|Newcastle|Nottingham|Leicester)\b|🇬🇧|🏴', re.I)


def _all(rx, t):
    return [m.group(0) for m in rx.finditer(t or '')]


def place_hits(text):
    strong = list(dict.fromkeys(_all(_STRONG_RX, text)))
    weak = list(dict.fromkeys(_all(_WEAK_RX, text)))
    return strong, weak


def uk_score(text, author_location='', author_description='', geo_country='', channel_prior=0.0, official=False):
    t = text or ''
    s, why = 0.0, []
    strong, weak = place_hits(t)
    if strong:
        s += 3 + min(len(strong) - 1, 2); why.append('place:' + ','.join(strong[:3]))
    if weak:
        s += 1.0; why.append('weakplace:' + ','.join(weak[:3]))
    if POLICE_RX.search(t):
        s += 3; why.append('uk-police/court')
    n = len(set(m.lower() for m in _all(UK_THINGS, t)))
    if n:
        s += min(n, 3) * 1.2; why.append(f'uk-things:{n}')
    if UK_SLANG.search(t):
        s += 0.8; why.append('uk-slang')
    if PLATE.search(t):
        s += 1.5; why.append('uk-plate')
    if POUNDS.search(t):
        s += 1.5; why.append('gbp')
    if UK_WORDS.search(t):
        s += 1.5; why.append('uk-word')   # R4: was 3; a bare 'UK' needs a second signal
    loc = (author_location or '') + ' ' + (author_description or '')
    if UK_LOC.search(loc) or _STRONG_RX.search(loc):
        s += 2.5; why.append('author-uk')
    if geo_country == 'GB':
        s += 5; why.append('geo-GB')
    elif geo_country:
        s -= 5; why.append('geo-' + geo_country)
    if channel_prior:
        s += 4 * channel_prior; why.append(f'channel-prior:{channel_prior:g}')
    if official:
        s += 4; why.append('official-account')
    f = set(m.lower() for m in _all(FOREIGN, t))
    if f:
        s -= 3.5 + 1.0 * min(len(f) - 1, 3); why.append('foreign:' + ','.join(sorted(f)[:4]))
    if DOLLARS.search(t):
        s -= 2; why.append('usd')
    us = set(m.lower() for m in _all(US_SPELL, t))
    if us:
        s -= 0.7 * min(len(us), 3); why.append('us-usage:' + ','.join(sorted(us)[:3]))
    if loc.strip() and FOREIGN.search(loc) and not UK_LOC.search(loc):
        s -= 2.5; why.append('author-foreign')
    return s, why


INC_SPECIFIC = re.compile(r"""\b(stab(bed|bing|bings|s|ber|bers)?\b|stab vest|knife|knives|machete|zombie knife|bladed|shoot(ing|er|out)|gunman|gunfire|firearms?|
murder\w*|manslaughter|robber\w*|robbed|mugg\w*|snatch\w*|thie(f|ves)|theft|stolen|steal\w*|shoplift\w*|burglar\w*|burgled|
looting|looters?|ram[- ]?raid\w*|carjack\w*|assault\w*|punch\w*|brawl\w*|scuffle\w*|scrap(ping)?|punch-?up|riot\w*|disorder|affray|arson\w*|
fire[- ]?bomb\w*|petrol bomb\w*|molotov|acid attack|vandal\w*|criminal damage|hit[- ]and[- ]run|road rage|dangerous driv\w*|drink[- ]driv\w*|
drug[- ]driv\w*|near[- ]miss|wrong way|police chase|pursuit|failed to stop|tasered|taser|arrest\w*|handcuff\w*|detained|cannabis farm|
drugs? (bust|raid|deal\w*|found|seized)|county lines|kidnap\w*|abduct\w*|hostage|manhunt|CCTV|dashcam|dash cam|bodycam|body[- ]worn|
doorbell (camera|footage)|ring (camera|doorbell|footage)|caught on camera|jailed|sentenced|convicted|charged with|pleaded guilty|
anti-?social|intimidat\w*|racially aggravated|hate crime|fare dodg\w*|trespass\w*|stalk\w*|metro-?surf\w*|train surf\w*|crush|
clashes with police|clashed with police|fled (from )?police|chased (down|by police)|mob|yobs?|thugs?|rampage|attacked|beaten up|beat up|
sucker-?punch\w*|headbutt\w*|glassed|threatened|seized|(street|mass|huge|massive|violent|big) fight|fights? (breaks|broke) out|fighting (in|at|on|outside)|held (him |her |a man |a woman )?down|hold (him|her|a man|a woman) down|pinned (him|her|them|a man|a woman|down|to the (ground|floor))|restrain\w*|wrestl\w*|ejected|thrown out of|escorted (him |her )?out|raid(ed)? (a|the|three|homes?|propert\w+)|wanted (man|suspect|by police)|appeal for (information|witnesses)|accident|red[- ]light runners?|(ran|jumped|jumping|running) (a|the) red( light)?|almost (hit|took out|killed)|nearly (hit|took out|killed)|rear-?ended|close call|brake[- ]check\w*|undertak(e|es|ing|en)|dangerous(ly)? overtak\w*|maniac|police incident|large police presence|cordon (is )?in place|crime scene)\b""".replace('\n', ''), re.I)
INC_GENERIC = re.compile(r"""\b(attack\w*|fight\w*|kick\w*|beat(en|ing)?|violen\w*|crash\w*|collision|killed|shot|explosion|bomb|terror\w*|
footage|scenes?|chaos|chaotic|lawless\w*|carnage|gang|dealer|raid\w*|confronted|chased|police|officers?|injured|hospital|air ambulance|
emergency services|cordon|forensic\w*|dangerous|threat\w*|harass\w*|abuse\w*|appeal)\b""".replace('\n', ''), re.I)


HARD_NON = re.compile(r'^(recruit|join|we.?re hiring|careers?|apply now|open day|awareness|prevention|calendar|did you know|top tips|tips|advice|campaign|inquiry|podcast|webinar|trailer|episode|documentary|emmerdale|eastenders|coronation street|hollyoaks|goanimate|cartoon|animation|anime|ai[- ]generated|ai video|deepfake|simulation|reenactment|re-enactment|parody|satire|prank|skit)', re.I)


SPORT = re.compile(r"""\b(VAR|gameweek|GW\d+|xG|referee|offside|penalty|penalties|kick-?off|fixture|scoreline|league table|
title fight|heavyweight|cruiserweight|boxing (match|fight|night|event|bout)|boxer|ring ?walk|undercard|knockout|Fury|Joshua|Usyk|UFC|MMA|sparring|
goalkeeper|striker|midfielder|transfer|manager sacked|Champions League|FA Cup|Carabao|\d-\d (win|loss|draw|defeat)|(win|draw|lost|beat) \d-\d)\b""".replace('\n', ''), re.I)
SPORT_INCIDENT = re.compile(r'\b(fans? (fight|brawl|clash|attack|riot|disorder|arrest)\w*|pitch invader|thrown onto the pitch|coin|flare|stab(bed|bing|bings|s|ber|bers)?\b|arrest\w*|police|disorder|riot\w*)\b', re.I)
POLITICS = re.compile(r"""\b(Starmer|Keir|Sadiq|Khan\'?s London|Burnham|Farage|Trump|Mamdani|Badenoch|Labour|Tor(y|ies)|Reform UK|mandate|
two-?tier|this is England|white minority|demograph\w*|immigration polic\w*|open borders|globalist\w*|woke|the left|leftists?|MPs?|Home Secretary|
Prime Minister|government|Parliament|Downing Street|Westminster|election|voters?|Gerry|Provos)\b""".replace('\n', ''), re.I)
# figurative uses that read like incidents
FIGURATIVE = re.compile(r"""\b(stabbed (\w+ )?in the (back|ass|arse)|back-?stab(bed|bing|bings|s|ber|bers)?\b|daylight robbery|highway robbery|robbed (us|them|you|me|blind|of (the|a) (win|point|goal|title|penalty))|
(were|was|got|get) robbed\b(?! (at|in|by|outside|on the))|shooting (star|through the sky|stars)|killed it|killing it|murdered (it|that|the (song|beat|track))|
attack(ing)? (midfield\w*|line)|bomb(ed)? (it|the exam)|fire(d)? (back|up)|fight (for|against) (justice|change|freedom)|(insurance|car) scams? are|(affective|eating|personality|mental|stress|anxiety|bipolar|sleep) disorders?|shooting (a |the )?(video|film|scene|ad))""".replace('\n', ''), re.I)


def specific_count(text):
    return len(set(m.lower() for m in _all(INC_SPECIFIC, FIGURATIVE.sub(' ', text or ''))))


def incident_score(text):
    t = FIGURATIVE.sub(' ', text or '')
    spec = set(m.lower() for m in _all(INC_SPECIFIC, t))
    gen = set(m.lower() for m in _all(INC_GENERIC, t)) - spec
    s = min(len(spec), 4) * 1.5 + min(len(gen), 4) * 0.6
    why = []
    if spec:
        why.append('inc:' + ','.join(sorted(spec)[:5]))
    if gen:
        why.append('inc-weak:' + ','.join(sorted(gen)[:4]))
    non = set(m.lower() for m in _all(NONINCIDENT, t))
    if non:
        pen = 1.5 * min(len(non), 3)
        hard = any(HARD_NON.search(n) for n in non)
        if len(spec) >= 2 and not hard:
            pen = min(pen, 0.5)
        elif spec and not hard:
            pen = min(pen, 1.0)
        s -= pen; why.append('non-incident:' + ','.join(sorted(non)[:4]))
    sp = set(m.lower() for m in _all(SPORT, t))
    if sp and not SPORT_INCIDENT.search(t) and not POLICE_RX.search(t):
        s -= 3.0; why.append('sport:' + ','.join(sorted(sp)[:3]))
    pol = set(m.lower() for m in _all(POLITICS, t))
    if pol:
        pen = min(len(pol), 2) * 1.0
        if len(spec) >= 3:
            pen = 0.5
        s -= pen; why.append('politics:' + ','.join(sorted(pol)[:3]))
    return s, why


def category(text):
    t = text or ''
    rules = [
        ('attempted_abduction', r'\b(abduct\w*|kidnap\w*)'),
        ('murder_homicide', r'\b(murder\w*|manslaughter|homicide|killed)\b'),
        ('knife_crime', r'\b(knife|knives|stab(bed|bing|bings|s|ber|bers)?\b|machete|bladed|blade|zombie knife|sword)\b'),
        ('firearms_drugs', r'\b(firearms?|guns?|shooting|shot|cannabis|cocaine|heroin|drugs?|county lines)\b'),
        ('sexual_offences', r'\b(rape\w*|sexual\w*|indecent\w*)\b'),
        ('robbery', r'\b(robber\w*|robbed|mugg\w*|carjack\w*|snatch\w*)\b'),
        ('theft', r'\b(thie(f|ves)|theft|stolen|steal\w*|shoplift\w*|burglar\w*|burgled|looting)\b'),
        ('public_disorder', r'\b(riot\w*|disorder|affray|brawl\w*|mob|antisocial|anti-social)\b'),
        ('road_safety', r'\b(dashcam|dash cam|crash\w*|collision|near[- ]miss|wrong way|dangerous driving|drink[- ]driv\w*|road rage|failed to stop|pursuit|police chase)\b'),
        ('violent_assault', r'\b(assault\w*|attack\w*|punch\w*|kick\w*|beat(en|ing)?|fight\w*|violen\w*)\b'),
    ]
    for cat, rx in rules:
        if re.search(rx, t, re.I):
            return cat
    return 'other_serious'


def exclusions(text, official=False):
    """Hard skips. Returns list of reasons (empty = ok)."""
    t = text or ''
    out = []
    if GORE.search(t):
        out.append('gore/nsfw')
    if SEXUAL.search(t) and not official and not re.search(r'\b(do you recognise|released? (a |an )?(cctv )?image|appeal|police want to (trace|identify|speak)|jailed|sentenced|convicted)\b', t, re.I):
        out.append('sexual-offence (social clip)')
    if CHILD.search(t) and not official and re.search(r'\b(victim|attacked|assaulted|hit|punched|beaten|bullied|bully\w*)\b', t, re.I):
        out.append('child victim (social clip)')
    return out


def recycled_markers(text, current_year=2026):
    t = text or ''
    out = []
    m = RECYCLED.search(t)
    if m:
        out.append('recycled-marker:' + m.group(0)[:30])
    return out


# R6: public-information campaigns, education and advice posts. These are often official and well-produced,
# so they beat the UK/incident thresholds; they are not reports of an incident.
CAMPAIGN = re.compile(r"""\b(if you (drink|drive|see|are|have|know|suspect|witness)|don'?t (drink|drug) and drive|never too early|keep (one|an) eye|
top tips?|remember to|make sure (you|your)|here'?s how|how to (stay|keep|protect|report)|stay safe|be (aware|vigilant|alert)|
lights? go(es)? green|find out more|learn more|sign up|campaign|operation \w+ (is|returns|launches)|awareness|education(al)? (video|session|programme)|
prevention (video|advice|week)|some presents|this (christmas|festive season|winter),? (please|don'?t|remember|we)|put (your|other people'?s) lives at risk|
the consequences|could cost you|think before|please (share|report|don'?t)|helpline|support (is|available)|we('re| are) here to help|
#\w*(campaign|awareness|safety)\w*|road safety (week|tips|advice)|safety (tips|advice|message)|knife crime (education|workshop|session)|
school(s)? (visit|workshop|session)|breath and drug tests|roadside checks|tests completed|translates|street lingo|POV:|introducing|meet (the|our) (team|officers?|horse|dog)|behind the scenes|day in the life|nativity|police horse|new name|name (our|your|the) (horse|dog|puppy)|our officers (visited|delivered|spoke)|delivered (a )?(session|workshop|talk)|community engagement)\b""".replace('\n', ''), re.I)
CONCRETE = re.compile(r"\b(arrested|charged|jailed|sentenced|convicted|pleaded guilty|found guilty|do you recognise|appeal for (information|witnesses)|"
                      r"(was|were|has been|have been) (stabbed|attacked|assaulted|robbed|killed|hit|injured|seized|stolen)|cctv shows|footage shows|"
                      r"captured on|caught on (camera|cctv|dashcam)|arrest footage|(bodycam|body-?worn|dashcam|pursuit|drone) footage|happened (on|at|in)|on (monday|tuesday|wednesday|thursday|friday|saturday|sunday))\b", re.I)
FOREIGN_POLITICIAN = re.compile(r"\b(former|ex-?)\s?(\w+\s){0,2}(governor|minister|president|senator|prime minister|premier|mayor of (?!london|manchester|greater))\b|"
                                r"\b(governor|senator) of\b", re.I)


def campaign_hits(text):
    return sorted(set(m.lower() for m in _all(CAMPAIGN, text or '')))


# R7: a minor's age anywhere in a social clip -> human review (never auto-publish clips that may identify children)
MINOR_AGE = re.compile(r"\b(([1-9]|1[0-7])|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen)[- ]years?[- ]olds?\b|"
                       r"\b(school ?boys?|school ?girls?|pupils|toddlers?|bab(y|ies)|kids|children)\b", re.I)

# R7: retrospectives - an explicit date (or a 19xx/20xx year) well before the post, with no court outcome reported today
MONTHS = 'january|february|march|april|may|june|july|august|september|october|november|december'
DATE_RX = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)? (" + MONTHS + r"),? (20\d\d|19\d\d)\b|\b(" + MONTHS + r") (\d{1,2}),? (20\d\d|19\d\d)\b|\b(\d{1,2})[-/.](\d{1,2})[-/.](19\d\d|20\d\d)\b", re.I)
DATE_NOYEAR_RX = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)? (" + MONTHS + r")\b(?!,? (?:19|20)\d\d)|\b(" + MONTHS + r") (\d{1,2})(?:st|nd|rd|th)?\b(?!,? (?:19|20)\d\d)(?!\d)", re.I)
COURT_TODAY = re.compile(r"\b(jailed|sentenced|convicted|found guilty|pleaded guilty|admits?|charged|court|trial|jury|inquest|appeal(ing)? for|released (cctv|footage|images?)|now|today|tonight)\b", re.I)


NOYEAR_RULE = False   # R8 tried 'May 28'-style dates without a year: hit 3 valid dev police appeals/arrest clips, saved nothing. Off.


def old_event_date(text, created):
    """Return the stale date string if the post narrates a dated event >21 days before it was posted and reports nothing new."""
    import datetime as _dt
    if not created:
        return ''
    t = text or ''
    for m in DATE_RX.finditer(t):
        try:
            if m.group(1):
                d = _dt.datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", '%d %B %Y')
            elif m.group(4):
                d = _dt.datetime.strptime(f"{m.group(5)} {m.group(4)} {m.group(6)}", '%d %B %Y')
            else:
                d = _dt.datetime(int(m.group(9)), int(m.group(8)), int(m.group(7)))
        except ValueError:
            continue
        d = d.replace(tzinfo=_dt.timezone.utc)
        if (created - d).days > 21 and not COURT_TODAY.search(t):
            return m.group(0)
        if d.year < 2000:
            return m.group(0)
    yr = created.year
    for m in (DATE_NOYEAR_RX.finditer(t) if NOYEAR_RULE else ()):
        g = m.groups()
        day, mon = (g[0], g[1]) if g[0] else (g[3], g[2])
        try:
            d = _dt.datetime.strptime(f"{day} {mon} {yr}", '%d %B %Y').replace(tzinfo=_dt.timezone.utc)
        except ValueError:
            continue
        if d > created + _dt.timedelta(days=2):
            d = d.replace(year=yr - 1)
        if (created - d).days > 21 and not COURT_TODAY.search(t):
            return m.group(0)
    return ''


CLICKBAIT = re.compile(r"\b(the real controversy|what happens next|you won'?t believe|wait (for it|till the end)|watch (till|to) the end)\b", re.I)
US_STATE_LOC = re.compile(r",\s*(AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY)\b")
POLITICIAN_SPEAKS = re.compile(r"^\W*(\S+\s){0,3}(Andy Burnham|Burnham|Keir Starmer|Starmer|Sadiq Khan|Nigel Farage|Farage|Kemi Badenoch|Badenoch|Home Secretary|Prime Minister|Justice Secretary|Shabana Mahmood|Yvette Cooper)\b.{0,60}\b(says|said|announces|vows|told|tells|calls|claims|blasts|slams)\b", re.I)

# R7: soft/PR content from official accounts - always a strong penalty, whatever incident words appear
SOFT_CONTENT = re.compile(r"\b(breath and drug tests|roadside checks|tests completed|translates|street lingo|POV:|introducing|nativity|police horse|new name|"
                          r"behind the scenes|day in the life|meet (the|our) (team|officers?|horse|dog)|name (our|your|the) (horse|dog|puppy))", re.I)
