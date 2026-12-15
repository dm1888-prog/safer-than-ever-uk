"""Judge bridge (R5 invention): a second opinion on the borderline band only.

Rules decide everything first. Items the rules would accept or send to review, that come from accounts
with no track record (not an official police/newsroom feed, not a proven seed), are written to a queue.
A Grok Bot TS cell asks the bot's small decision model one yes/no question per item and writes
verdicts back ({key: p_yes}). The judge can only:
  * veto   - rules-accept  + p_yes < VETO   -> reject ("judge: not a specific UK incident clip")
  * promote- rules-review  + p_yes >= PROMOTE and the UK score passes on its own -> accept
It never sees anything but the post text, never writes text into a record, and its absence just means
the rules-only result stands. Exclusions, freshness, dedupe and embed checks are never overridden.
"""
import json
from pathlib import Path

from .sources import SEED_X

VETO = 0.4      # R7: fresh-window audit showed 0.25 let through p=0.25-0.47 noise (EXPERIMENTS.md)
PROMOTE = 0.85
LOWCONF = 0.65   # R8: a weak rules-accept (confidence < LOWCONF) also needs judge p >= LOWCONF_P
LOWCONF_P = 0.6
PROMOTE_MIN_INC = 1.0   # R6: never promote a post with almost no incident language (drivingUK 'feedback' clip)

QUESTION = ("Read the social media post in `{k}` (author handle and text). Answer yes only if the post's video most likely shows a "
            "specific, real, recent incident that happened in the United Kingdom: a crime, police action or arrest, violence, disorder, "
            "theft, a dangerous-driving or road-safety incident, or a court/sentencing news report about such an incident. Answer no if it "
            "is mainly political commentary, crime statistics, opinion, an advert or promotion, sport, entertainment, a public-information "
            "campaign or advice, an old case retrospective, an event outside the UK, or if no concrete incident is described.")


def eligible(c, d):
    if d.status not in ('accept', 'review'):
        return False
    if c.official or (c.extra or {}).get('kind') in ('official', 'aggregator'):
        return False
    if c.platform == 'x' and SEED_X.get(c.author_handle, 0) >= 6 and d.status == 'accept':
        return False   # proven seed accounts: rules are already precise there
    if any(r.startswith('child involved') or r.startswith('text matches') or r.startswith('short caption') for r in d.reasons):
        return False   # human review stays human
    return True


def queue_item(c, text):
    return {'key': c.key, 'author': c.author_handle or '', 'text': (text or '')[:700]}


def load(path):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else {}


def apply(c, d, verdicts, uk_min):
    p = verdicts.get(c.key)
    if p is None:
        return d
    if d.status == 'accept' and (p < VETO or (d.confidence < LOWCONF and p < LOWCONF_P)):
        d.status = 'reject'; d.reasons = d.reasons + [f'judge: not a specific UK incident clip (p={p:.2f})']
    elif d.status == 'review' and p >= PROMOTE and d.inc >= PROMOTE_MIN_INC and d.uk >= uk_min and d.age_h is not None and eligible(c, d):
        d.status = 'accept'; d.reasons = d.reasons + [f'judge: promoted (p={p:.2f})']
    else:
        d.reasons = d.reasons + [f'judge p={p:.2f}']
    return d
