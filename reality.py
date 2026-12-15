#!/usr/bin/env python3
"""Official figures that can sit beside a clip. Missing data returns nothing.

Numbers are copied from data/official-stats.json. There is no per-force
table in that file, so a panel never claims to be a force rate. Per-person
figures appear only when the release itself published one.
"""

# Archive category -> (snapshot field, charge-group or '').
MATCH = {
    'murder_homicide': ('homicide', ''),
    'knife_crime': ('knife', ''),
    'sexual_offences': ('sexual', 'Sexual offences'),
    'robbery': ('robbery', 'Robbery'),
    'violent_assault': ('violence', 'Violence against the person'),
    'public_disorder': ('public_order', 'Public order offences'),
    'theft': ('theft_charge', 'Theft offences'),
    'firearms_drugs': ('firearms', ''),
}


def _gap(stats, group):
    if not group:
        return None
    for row in (stats.get('outcomes_gap') or {}).get('by_offence_group') or []:
        if row.get('offence_group') == group and row.get('charged_summonsed_pct') is not None:
            return row['charged_summonsed_pct']
    return None


def build_panels(stats):
    """category -> panel dict. Categories with no clean published figure are absent."""
    ons = stats.get('ons_crime') or {}
    prc = ons.get('police_recorded_crime') or {}
    outcomes = stats.get('outcomes_gap') or {}
    source = ons.get('source_url') or ''
    outcome_url = outcomes.get('source_url') or ''
    period = ons.get('period') or ''
    coverage = ons.get('coverage') or 'England and Wales'
    panels = {}

    def base(title):
        return {
            'title': title,
            'coverage': coverage,
            'period': period,
            'lines': [],
            'source': ons.get('release_title') or 'ONS Crime in England and Wales',
            'source_url': source,
            'note': 'England and Wales figure from the published release. Not a force rate and not a street rate. Archive volume is a different count.',
        }

    homicide = base('Police-recorded homicide')
    if prc.get('homicide') is not None:
        homicide['lines'].append({
            'label': 'Recorded offences',
            'value': f"{prc['homicide']:,}",
            'detail': prc.get('homicide_change') or '',
        })
    if prc.get('homicide_rate_per_million') is not None:
        homicide['lines'].append({
            'label': 'Published rate',
            'value': f"{prc['homicide_rate_per_million']} per million people",
            'detail': 'The release states this rate. It is not calculated here.',
        })
    if homicide['lines']:
        panels['murder_homicide'] = homicide

    knife = base('Knife or sharp-instrument offences')
    if prc.get('knife_or_sharp_instrument_offences') is not None:
        knife['lines'].append({
            'label': 'Recorded offences',
            'value': f"{prc['knife_or_sharp_instrument_offences']:,}",
            'detail': prc.get('knife_change') or '',
        })
        panels['knife_crime'] = knife

    sexual = base('Police-recorded sexual offences')
    if prc.get('sexual_offences') is not None:
        sexual['lines'].append({
            'label': 'Recorded offences',
            'value': f"{prc['sexual_offences']:,}",
            'detail': prc.get('sexual_offences_change') or '',
        })
    charged = _gap(stats, 'Sexual offences')
    if charged is not None:
        sexual['lines'].append({
            'label': 'Charged or summonsed',
            'value': f'{charged}%',
            'detail': 'Home Office outcome, sexual offences. Not this case.',
        })
        sexual['outcome_url'] = outcome_url
    if sexual['lines']:
        panels['sexual_offences'] = sexual

    robbery = base('Police-recorded robbery')
    if prc.get('robbery') is not None:
        robbery['lines'].append({
            'label': 'Recorded offences',
            'value': f"{prc['robbery']:,}",
            'detail': prc.get('robbery_change') or '',
        })
    charged = _gap(stats, 'Robbery')
    if charged is not None:
        robbery['lines'].append({
            'label': 'Charged or summonsed',
            'value': f'{charged}%',
            'detail': 'Home Office outcome, robbery. Not this case.',
        })
        robbery['outcome_url'] = outcome_url
    if robbery['lines']:
        panels['robbery'] = robbery

    violence = base('Police-recorded violence against the person')
    if prc.get('violence_against_the_person') is not None:
        violence['lines'].append({
            'label': 'Recorded offences',
            'value': f"{prc['violence_against_the_person']:,}",
            'detail': prc.get('violence_against_the_person_change') or '',
        })
    charged = _gap(stats, 'Violence against the person')
    if charged is not None:
        violence['lines'].append({
            'label': 'Charged or summonsed',
            'value': f'{charged}%',
            'detail': 'Home Office outcome for the published group, not this one case.',
        })
        violence['outcome_url'] = outcome_url
    if violence['lines']:
        panels['violent_assault'] = violence

    public = base('Police-recorded public order offences')
    if prc.get('public_order_offences') is not None:
        public['lines'].append({
            'label': 'Recorded offences',
            'value': f"{prc['public_order_offences']:,}",
            'detail': '',
        })
    charged = _gap(stats, 'Public order offences')
    if charged is not None:
        public['lines'].append({
            'label': 'Charged or summonsed',
            'value': f'{charged}%',
            'detail': 'Home Office outcome, public order offences.',
        })
        public['outcome_url'] = outcome_url
    if public['lines']:
        panels['public_disorder'] = public

    theft = base('Theft offences, charge or summons')
    charged = _gap(stats, 'Theft offences')
    if charged is not None:
        theft['lines'].append({
            'label': 'Charged or summonsed',
            'value': f'{charged}%',
            'detail': 'Home Office outcome for theft offences. A count of theft is not this percentage.',
        })
        theft['outcome_url'] = outcome_url
        theft['source'] = outcomes.get('source') or theft['source']
        theft['source_url'] = outcome_url or theft['source_url']
        panels['theft'] = theft

    guns = base('Offences involving firearms')
    if prc.get('firearm_offences') is not None:
        guns['lines'].append({
            'label': 'Recorded firearms offences',
            'value': f"{prc['firearm_offences']:,}",
            'detail': (prc.get('firearm_change') or '') + ' Drug offences are not included in this line.',
        })
        panels['firearms_drugs'] = guns
    return panels


def panel_for(stats, category, nation):
    """None when the release does not cover that nation or category."""
    nation = nation or ''
    if nation in ('Scotland', 'Northern Ireland'):
        return None
    return build_panels(stats).get(category)
