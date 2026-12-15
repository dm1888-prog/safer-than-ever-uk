"""Decision: accept / review / reject with an explainable confidence."""
import datetime as dt
import math
import re
from dataclasses import dataclass, field

from . import signals
from .ids import parse_iso
from .sources import SEED_X, UK_SUBS

DEFAULTS = {
    'uk_min': 3.0,          # UK-ness score needed
    'inc_min': 1.5,         # incident score needed
    'max_age_h': 72,        # older than this when discovered = not fresh
    'review_margin': 1.0,   # within this of a threshold -> review instead of reject
    'seed_bonus': 2.0,
    'trust_relief': 0.6,
    'sensitive_penalty': 0.0,
    'inc_min_open': 2.1,
    'min_words_open': 8,    # R6: unknown-account captions shorter than this go to review    # R5: X open-search posts from unknown accounts (not seed, not official)
}


@dataclass
class Decision:
    status: str                    # accept | review | reject
    confidence: float
    reasons: list = field(default_factory=list)
    uk: float = 0.0
    inc: float = 0.0
    age_h: float = None
    category: str = ''

    @property
    def accept(self):
        return self.status == 'accept'


BOILER = re.compile(r'(follow us|subscribe|download our app|sign up|newsletter|facebook:|instagram:|tiktok:|twitter:|x:|whatsapp|'
                    r'more from|watch more|for more (news|videos)|visit our website|support us|become a member)', re.I)


def clean_text(c):
    """Caption plus the useful part of a description: stop at the first social/boilerplate line, drop bare URLs."""
    t = c.text or ''
    if c.platform in ('youtube', 'dailymotion'):
        m = BOILER.search(t)
        if m:
            t = t[:m.start()]
    return re.sub(r'https?://\S+', ' ', t)


LOCAL_NEWS = {n.lower() for n in ['Manchester Evening News', 'Birmingham Live', 'Liverpool Echo', 'Wales Online', 'BBC London', 'STV News',
              'Belfast Live', 'Daily Record', 'KMTV Kent', 'Bristol Live', 'Leeds Live', 'Nottinghamshire Live', 'Chronicle Live', 'Northern Echo',
              'Yorkshire Live', 'LancsLive', 'Plymouth Live', 'LeicestershireLive', 'CoventryLive', 'MyLondon', 'Derbyshire Live', 'Belfast Telegraph']}
DM_PRIOR = {'uklocaltv': 1.0}


def source_prior(c):
    """R4: local UK newsrooms rarely post world news -> 0.75; national/world newsrooms 0.3."""
    if c.adapter == 'youtube-rss':
        if c.official or (c.extra or {}).get('kind') == 'aggregator':
            return 1.0
        names = {(c.author_name or '').lower(), (c.author_handle or '').lower()}
        return 0.75 if names & LOCAL_NEWS else 0.3
    if c.platform == 'dailymotion' and (c.author_handle or '').lower() in DM_PRIOR:
        return DM_PRIOR[(c.author_handle or '').lower()]
    if c.platform == 'reddit' and (c.extra or {}).get('subreddit') is not None:
        return 1.0 if c.extra['subreddit'].lower() in UK_SUBS else 0.0   # recomputed from the current sub list
    return c.channel_prior


def scoring_text(c):
    ex = c.extra or {}
    return ' \n'.join(x for x in (clean_text(c), ex.get('embedded_text', ''), ex.get('context', '')) if x)


def decide(c, now=None, cfg=None, index=None):
    cfg = dict(DEFAULTS, **(cfg or {}))
    now = now or dt.datetime.now(dt.timezone.utc)
    text = scoring_text(c)
    why = []
    short_caption = False
    if c.has_video is False:
        return Decision('reject', 0.0, ['no video attached'])
    ex = signals.exclusions(text, official=c.official)
    if c.sensitive and signals.GORE.search(text):
        ex.append('flagged sensitive + gore terms')
    if ex:
        return Decision('reject', 0.0, ex)
    rec = signals.recycled_markers(text)
    created = parse_iso(c.created_at)
    od = signals.old_event_date(text, created)
    if od:
        rec = rec + [f'retrospective: dated {od}']
    age_h = (now - created).total_seconds() / 3600 if created else None
    if rec:
        return Decision('reject', 0.0, rec, age_h=age_h)
    if age_h is None:
        why.append('no post time')
    elif age_h > cfg['max_age_h']:
        return Decision('reject', 0.0, [f'old: {age_h:.0f}h > {cfg["max_age_h"]}h'], age_h=age_h)
    elif age_h < -2:
        why.append('clock skew')
    if index is not None:
        kind, detail = index.check(c)
        if kind in ('duplicate', 'repost'):
            return Decision('reject', 0.0, [f'{kind}: {detail}'], age_h=age_h)
        if kind == 'possible-repost':
            why.append(detail)
    uk, uw = signals.uk_score(text, c.author_location, c.author_description, c.geo_country, source_prior(c), c.official)
    inc, iw = signals.incident_score(text)
    camp = signals.campaign_hits(text)
    if signals.CLICKBAIT.search(text):
        inc -= 3.0; iw.append('clickbait teaser(-3)')
    if signals.SOFT_CONTENT.search(text):
        inc -= 4.0; iw.append('soft/PR content(-4)')
    if camp:
        # R6: campaign/advice language. Hard unless the post also reports a concrete event.
        pen = 1.0 if signals.CONCRETE.search(text) else 4.0
        inc -= pen; iw.append(f'campaign/advice:{",".join(camp[:3])}(-{pen:g})')
    if signals.US_STATE_LOC.search(c.author_location or '') or re.search(r'\b(Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Florida|Georgia, ?USA|Illinois|Indiana|Kentucky|Louisiana|Maryland|Massachusetts|Michigan|Minnesota|Missouri|Nevada|New Jersey|New York|North Carolina|Ohio|Oklahoma|Oregon|Pennsylvania|South Carolina|Tennessee|Texas|Virginia|Washington|Wisconsin|USA|United States)\b', (c.author_location or '') + ' ' + (c.author_description or '')):
        uk -= 5.0; uw.append('author-us-state')
    if signals.POLITICIAN_SPEAKS.search(text):
        inc -= 3.0; iw.append('politician-speaks')
    if c.official and not signals.CONCRETE.search(text) and signals.specific_count(text) < 2:
        inc -= 2.0; iw.append('official: no concrete incident')
    if signals.FOREIGN_POLITICIAN.search(text):
        uk -= 4.0; uw.append('foreign-politician')
    if 'uk-word' in uw and signals.specific_count(text) >= 2:
        uk += 1.5; uw.append('uk-word+concrete-incident')
    seed = SEED_X.get(c.author_handle) if c.platform == 'x' else None
    inc_min = cfg['inc_min']
    if c.platform == 'x' and not c.official and not SEED_X.get(c.author_handle):
        inc_min = max(inc_min, cfg['inc_min_open'])
        nwords = len([w for w in re.sub(r'https?://\S+|[#@]\w+', ' ', c.text or '').split() if re.search(r'[A-Za-z]', w)])
        if nwords < cfg['min_words_open']:
            why.append(f'short caption ({nwords} words): human review')
            short_caption = True
    foreign_no_place = any(w.startswith('foreign:') for w in uw) and not any(w.startswith('place:') for w in uw)
    fh = [w for w in uw if w.startswith('foreign:')]
    if foreign_no_place and fh and len(fh[0].split(':', 1)[1].split(',')) >= 2:
        uk -= 4.0; uw.append('foreign-event:multi(-4)')   # R8: e.g. 'Thai police ... Pattaya ... Thailand' about a Briton abroad
    if seed and foreign_no_place:
        uw.append('seed-ignored:foreign')
        seed = None
    if seed:
        uk += cfg['seed_bonus'] * min(1.5, 0.5 + seed / 8)
        uw.append(f'seed-account:{seed}')
        inc_min -= cfg['trust_relief'] * min(1.0, seed / 10)   # proven incident accounts need less textual evidence
    if c.sensitive:
        inc -= cfg['sensitive_penalty']
    why += uw + iw
    conf = (1 / (1 + math.exp(-(uk - cfg['uk_min'] + 0.5)))) * (1 / (1 + math.exp(-1.5 * (inc - inc_min + 0.5))))
    if age_h is None:
        conf *= 0.8
    cat = signals.category(text)
    possible_repost = any(w.startswith('text matches') for w in why) or short_caption
    if not c.official and signals.MINOR_AGE.search(text) and cat != 'road_safety':
        why.append('child involved: human review (minor age / school)')
        possible_repost = True
    elif not c.official and signals.CHILD.search(text) and (cat in ('attempted_abduction', 'violent_assault', 'sexual_offences') or
            re.search(r'\b(grab\w*|snatch\w*|abduct\w*|kidnap\w*|attack\w*|assault\w*|punch\w*|hit|struck)\b', text, re.I)):
        why.append('child involved: human review (identifiable-child rule)')
        possible_repost = True   # forces review instead of auto-accept
    if signals.VIGILANTE.search(text):
        why.append('vigilantism: human review (never auto-accepted)')
        possible_repost = True
    if uk >= cfg['uk_min'] and inc >= inc_min and age_h is not None and not possible_repost:
        return Decision('accept', round(conf, 3), why, uk, inc, age_h, cat)
    if uk >= cfg['uk_min'] - cfg['review_margin'] and inc >= inc_min - cfg['review_margin']:
        return Decision('review', round(conf, 3), why, uk, inc, age_h, cat)
    return Decision('reject', round(conf, 3), why + ['below thresholds'], uk, inc, age_h, cat)
