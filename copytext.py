#!/usr/bin/env python3
"""Neutral lines for share cards, speech, the widget and the daily recap.

The archive pages still show the publisher's headline. These helpers are for
surfaces that travel further: an image, a spoken ticker, an embed on someone
else's site. They drop child references and names that sit in the victim
position of a headline. They do not invent a new account of the case.
"""
import re

SENSITIVE = {'sexual_offences', 'attempted_abduction', 'domestic_abuse'}
CHILD = re.compile(
    r"\b(\d{1,2}-year-old|aged?\s+\d{1,2}|\d{1,2}\s*-?\s*years?\s*old|"
    r"boy|girl|child|children|toddler|baby|pupil|schoolboy|schoolgirl|"
    r"teenager|teen|minor)\b",
    re.I,
)
VICTIM_OF = re.compile(
    r"\b(murder(?:ing|ed)?|killing|death|rape|raping|assault(?:ing|ed)?|"
    r"abduction|kidnap(?:ping|ped)?|grooming|abuse)\s+of\s+"
    r"[A-Z][A-Za-z'’\-]+(?:\s+[A-Z][A-Za-z'’\-]+){0,3}"
)


def country_of(row):
    """ISO-like country code. Missing means the current archive default, GB.

    The stored record is not rewritten. A later country can set `country`.
    """
    raw = ''
    if isinstance(row, dict):
        raw = row.get('country') or ''
    code = str(raw).strip().upper()
    return code or 'GB'


def _place(row):
    return row.get('location') or row.get('region') or 'the UK'


def _stage(row):
    return row.get('stage_tag') or row.get('stage') or 'Report'


def safe_headline(row):
    """A line that can leave the site without naming a victim or a child."""
    if not isinstance(row, dict):
        return 'Archive report'
    title = (row.get('title') or '').strip()
    place = _place(row)
    stage = _stage(row)
    if row.get('category') in SENSITIVE or CHILD.search(title) or VICTIM_OF.search(title):
        return f'{stage} in {place}'
    cleaned = VICTIM_OF.sub(lambda m: m.group(0).split(' of ')[0] + ' case', title)
    cleaned = CHILD.sub('', cleaned)
    cleaned = re.sub(r'\s{2,}', ' ', cleaned).strip(' -–—,;:')
    if len(cleaned) < 8:
        return f'{stage} in {place}'
    return cleaned
