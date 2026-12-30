"""Headlines about attacks outside the Middle East: news only. There are no past cases to
compare them with, so nothing here reaches the radar, the signals or a figure."""
import re
from typing import NamedTuple

from src.huginn_muninn import daily
from src.huginn_muninn.candidates import NON_MILITARY, regions_of

MAX_PLACES = 3
# Label -> words that place a headline there. A place that is not here is not seen.
PLACES = {
    'Cuba': ('cuba', 'cuban', 'cubans', 'havana'),
    'Venezuela': ('venezuela', 'venezuelan', 'caracas'),
    'Colombia': ('colombia', 'colombian', 'bogota'),
    'Mexico': ('mexico', 'mexican'),
    'Panama': ('panama', 'panamanian'),
    'Haiti': ('haiti', 'haitian'),
    'Greenland': ('greenland',),
    'Russia and Ukraine': ('ukraine', 'ukrainian', 'kyiv', 'russia', 'russian', 'moscow', 'kremlin', 'crimea'),
    'Belarus': ('belarus', 'belarusian'),
    'Moldova': ('moldova', 'moldovan', 'transnistria'),
    'Poland and the Baltics': ('poland', 'polish', 'estonia', 'estonian', 'latvia', 'latvian',
                               'lithuania', 'lithuanian', 'baltic'),
    'Serbia and Kosovo': ('serbia', 'serbian', 'kosovo'),
    'Armenia and Azerbaijan': ('armenia', 'armenian', 'azerbaijan', 'azerbaijani'),
    'Turkey': ('turkey', 'turkish', 'turkiye', 'türkiye'),
    'Egypt': ('egypt', 'egyptian'),
    'China and Taiwan': ('china', 'chinese', 'beijing', 'taiwan', 'taiwanese', 'taipei', 'south china sea'),
    'Korea': ('north korea', 'north korean', 'south korea', 'south korean', 'pyongyang', 'seoul'),
    'Japan': ('japan', 'japanese'),
    'Philippines': ('philippines', 'philippine', 'manila'),
    'India and Pakistan': ('india', 'indian', 'pakistan', 'pakistani', 'kashmir'),
    'Afghanistan': ('afghanistan', 'afghan', 'kabul', 'taliban'),
    'Myanmar': ('myanmar',),
    'Thailand and Cambodia': ('thailand', 'thai', 'cambodia', 'cambodian'),
    'Sudan': ('sudan', 'sudanese', 'khartoum', 'darfur'),
    'Ethiopia and Eritrea': ('ethiopia', 'ethiopian', 'eritrea', 'eritrean', 'tigray'),
    'Somalia': ('somalia', 'somali', 'mogadishu', 'somaliland'),
    'Congo and Rwanda': ('congo', 'congolese', 'rwanda', 'rwandan', 'm23'),
    'Nigeria': ('nigeria', 'nigerian'),
    'The Sahel': ('mali', 'malian', 'niger', 'burkina faso', 'sahel'),
}
# Phrases that hold a place word but mean somewhere else.
NOT_THE_PLACE = re.compile(r'\b(gulf of mexico|new mexico|panama city|indian ocean|china town)\b', re.I)
MIDDLE_EAST = re.compile(r'\b(west bank|palestin\w*|netanyahu|jerusalem|middle east|jordan valley)\b', re.I)
_FORCES = r'(?:forces|troops|soldiers|army|navy|rebels|militants|militia|gunmen|insurgents|jihadists)'
# Can only mean armed violence or a military move.
CLEAR = re.compile(
    r'\b(air ?strikes?|air raids?|invad(e|es|ed|ing)|invasion|shelling|shelled|assassinat\w*|massacres?|massacred|'
    r'gunmen|warplanes?|bombings?|bombed|bombs|bombardment|car bomb|blockade|shot down|live-fire|coup|'
    r'(suicide|car|roadside|truck) (blast|attack|explosion)|terror(ist)? attacks?|'
    r'(missile|drone|rocket|military|naval|mortar)s? (attack|strike|barrage|drill|offensive|action|assault)s?|'
    r'(missiles?|drones?|rockets?) (hit|hits|strike|strikes|struck|kill|kills|rain|fired|pound|target)|'
    r'(heavy|fierce) fighting|fighting (erupts|rages|breaks out|continues|intensifies|spreads|resumes)|'
    + _FORCES + r' (clash|clashes|capture|seize|storm|kill|cross|enter|advance|attack|open fire)|'
    r'war\b.*\bkill(s|ed)|kill(s|ed)\b.*\bwar|'
    r'seiz(e|es|ed|ing) (a |the |\w+ )?(ships?|vessels?|tankers?|islands?|towns?|city|territory|base))\b', re.I)
# Often armed violence, but also weather, accidents, labour, sport, politics and business.
MAYBE = re.compile(r'\b(attack(s|ed|ing)?|strik(e|es|ing)|struck|explosions?|blasts?|clash(es|ed)?|offensive|'
                   r'hits (?!record|back|new|high|low|out|\d))\b|'
                   r"\bhits (?=ukraine|russia|cuba|kyiv|moscow|taiwan|pakistan|india)", re.I)
OTHERWISE = re.compile(
    r'\b(earthquakes?|quake|typhoon|hurricane|cyclone|storms?|tsunami|lightning|wildfires?|floods?|heatwave|flu|'
    r'virus|disease|outbreak|heart|shark|panic|asthma|dogs?|bear|'
    r'chemical|factory|plant|coal|gas|rig|fireworks|warehouse|boiler|'
    r'rail|trains?|doctors?|nurses|teachers|pilots|workers?|unions?|wages?|pay|pensions?|walkout|cripple|general strike|'
    r'cricket|football|match|cup|final|league|rugby|tennis|olympics?|'
    r'speech|parliament|opposition|tariffs?|trade|economy|inflation|deals?|policy|critics|charm|'
    r'cyber\w*|ransomware|hackers?|sales|profits?|prices|box office)\b', re.I)


class Conflict(NamedTuple):
    place: str
    title: str
    link: str
    n: int      # headlines about it
    sites: int


def places_of(title):
    low = NOT_THE_PLACE.sub(' ', title).lower()
    return [place for place, words in PLACES.items()
            if any(re.search(r'\b' + re.escape(w) + r'\b', low) for w in words)]


def relevant(title):
    """Armed violence and a place outside the Middle East, and nothing from the Middle East."""
    if not places_of(title) or regions_of(title) or MIDDLE_EAST.search(title) or NON_MILITARY.search(title):
        return False
    return bool(CLEAR.search(title) or (MAYBE.search(title) and not OTHERWISE.search(title)))


def _words(title):
    return {w for w in re.findall(r'\w+', title.lower()) if len(w) > 3}


def _typical(items):
    """The headline that shares most words with the others; the oldest of equals."""
    sets = [_words(a['title']) for a in items]
    score = [sum(len(s & other) for other in sets) / (len(s) or 1) for s in sets]
    return min(zip(items, score), key=lambda p: (-p[1], daily.seen_at(p[0])))[0]


def conflicts(articles):
    """One entry per place, most reported first. A headline naming two places counts
    for the one that is reported most."""
    seen, left = set(), []
    for a in articles:
        title = ' '.join(str(a.get('title') or '').split())
        if a.get('url') and relevant(title) and title.casefold() not in seen:
            seen.add(title.casefold())
            left.append({**a, 'title': title})
    out = []
    while left:
        groups = {}
        for a in left:
            for place in places_of(a['title']):
                groups.setdefault(place, []).append(a)
        sites = {place: len({a.get('domain') for a in items}) for place, items in groups.items()}
        place = min(groups, key=lambda p: (-sites[p], -len(groups[p]), p))
        items = groups[place]
        best = _typical(items)
        out.append(Conflict(place, best['title'], best['url'], len(items), sites[place]))
        left = [a for a in left if a not in items]
    return out
