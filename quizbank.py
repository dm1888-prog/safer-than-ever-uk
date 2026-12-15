#!/usr/bin/env python3
"""Five questions whose choices are all published figures. One matches the period asked."""
import json


def _series_point(stats, key, index=-1):
    series = (stats.get('series') or {}).get(key) or {}
    points = series.get('points') or []
    if not points:
        return None, series
    return points[index], series


def _q(prompt, choices, answer, source, url, table):
    # choices are published numbers. answer must be one of them.
    if answer not in choices:
        raise ValueError(prompt)
    return {
        'prompt': prompt,
        'choices': choices,
        'answer': answer,
        'source': source,
        'url': url,
        'table': table,
    }


def _fmt(value, kind):
    if kind == 'pct':
        return f'{value:g}%'
    if isinstance(value, float) and value >= 100:
        return f'{value:,.0f}'
    if isinstance(value, float):
        return f'{value:g}'
    return f'{value:,}'


def build_quiz(stats):
    ons = stats.get('ons_crime') or {}
    ons_url = ons.get('source_url') or ''
    prison = (stats.get('prison_trend') or {}).get('points') or []
    questions = []

    latest, series = _series_point(stats, 'prc_homicide', -1)
    earlier, _ = _series_point(stats, 'prc_homicide', -4)
    oldest, _ = _series_point(stats, 'prc_homicide', 0)
    mid, _ = _series_point(stats, 'prc_homicide', len(series.get('points') or []) // 2)
    if latest and earlier and oldest and mid:
        questions.append(_q(
            f"Police-recorded homicide, {latest['period']}. Which figure is in the table?",
            [_fmt(p['value'], 'n') for p in (latest, earlier, mid, oldest)],
            _fmt(latest['value'], 'n'),
            'ONS Crime in England and Wales, police recorded homicide.',
            ons_url,
            series.get('source_table') or '',
        ))

    latest, series = _series_point(stats, 'charge_rate', -1)
    prev, _ = _series_point(stats, 'charge_rate', -2)
    back, _ = _series_point(stats, 'charge_rate', -6)
    old, _ = _series_point(stats, 'charge_rate', 0)
    if latest and prev and back and old:
        gap = stats.get('outcomes_gap') or {}
        questions.append(_q(
            f"Charge or summons rate, all recorded offences, {latest['period']}. Which figure is in the table?",
            [_fmt(p['value'], 'pct') for p in (latest, prev, back, old)],
            _fmt(latest['value'], 'pct'),
            gap.get('source') or 'Home Office crime outcomes.',
            gap.get('source_url') or '',
            series.get('source_table') or '',
        ))

    if len(prison) >= 2:
        last, prev = prison[-1], prison[-2]
        # Two real weeks, plus the capacity of the latest week, plus the first stored week.
        first = prison[0]
        cap = last.get('useable_operational_capacity')
        choices = [f"{last['population']:,}", f"{prev['population']:,}", f"{first['population']:,}"]
        if cap:
            choices.append(f"{cap:,}")
        questions.append(_q(
            f"Prison population in the MoJ weekly estate bulletin for the week of {last['week']}. Which figure is the population?",
            choices,
            f"{last['population']:,}",
            'Ministry of Justice, prison population weekly estate figures.',
            'https://www.gov.uk/government/publications/prison-population-weekly-estate-figures-2026',
            (stats.get('prison_trend') or {}).get('note') or '',
        ))

    latest, series = _series_point(stats, 'csew_violence', -1)
    prev, _ = _series_point(stats, 'csew_violence', -2)
    old, _ = _series_point(stats, 'csew_violence', 0)
    mid, _ = _series_point(stats, 'csew_violence', 10)
    if latest and prev and old and mid:
        questions.append(_q(
            f"CSEW violence with or without injury, {latest['period']}, thousands of incidents. Which figure is in the table?",
            [_fmt(p['value'], 'n') for p in (latest, prev, mid, old)],
            _fmt(latest['value'], 'n'),
            'ONS Crime Survey for England and Wales.',
            ons_url,
            series.get('source_table') or '',
        ))

    latest, series = _series_point(stats, 'prc_robbery', -1)
    prev, _ = _series_point(stats, 'prc_robbery', -2)
    old, _ = _series_point(stats, 'prc_robbery', 0)
    mid, _ = _series_point(stats, 'prc_robbery', len((stats.get('series') or {}).get('prc_robbery', {}).get('points') or []) // 2)
    if latest and prev and old and mid:
        questions.append(_q(
            f"Police-recorded robbery, {latest['period']}. Which figure is in the table?",
            [_fmt(p['value'], 'n') for p in (latest, prev, mid, old)],
            _fmt(latest['value'], 'n'),
            'ONS Crime in England and Wales, police recorded robbery.',
            ons_url,
            series.get('source_table') or '',
        ))

    if len(questions) != 5:
        raise RuntimeError(f'expected 5 quiz questions, got {len(questions)}')
    for i, q in enumerate(questions, 1):
        q['id'] = f'q{i}'
    return questions


def dumps(stats):
    return json.dumps({'questions': build_quiz(stats)}, ensure_ascii=False, indent=1)
