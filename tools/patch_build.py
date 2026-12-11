p='build.py'; s=open(p).read()
s=s.replace("TIER = {'tier1_official': 'Tier 1 Official', 'tier2_newsroom': 'Tier 2 Press'}","TIER = {'tier1_official': 'Tier 1 Official', 'tier2_newsroom': 'Tier 2 Press', 'tier3_video_evidence': 'Tier 3 Video Evidence'}\nPSTATUS = {'no_prosecution_known_at_post_date': 'No arrest or charge known when the footage was published', 'no_known_prosecution': 'No known prosecution', 'unprosecuted_video': 'Unprosecuted (video only)'}")
s=s.replace("""    if y:
        return""","""    em = v.get('embed_url') or ''
    if em.startswith('https://mnd-assets.mynewsdesk') or em.startswith('https://mnd-assets.mynewsdesk.dev'):
        return f'<figure class="vid"><iframe loading="lazy" src="{e(em)}" title="{t}" allowfullscreen></iframe><figcaption>{t} &middot; <a href="{e(u)}" rel="noopener" target="_blank">source page</a></figcaption></figure>'
    if y:
        return""")
s=s.replace("""    sent = f'<p class="sent"><b>Outcome:</b> {e(i["sentence"])}</p>' if i.get('sentence') else ''""","""    sent = f'<p class="sent"><b>Outcome:</b> {e(i["sentence"])}</p>' if i.get('sentence') else ''
    if i.get('prosecution_status'): sent += f'<p class="sent ps"><b>Status:</b> {e(PSTATUS.get(i["prosecution_status"], i["prosecution_status"]))}</p>'""")
# outcomes gap section
s=s.replace("""<h2 class="sec">Recording milestones</h2>{mil}""","""{gap_html(stats)}<h2 class="sec">Recording milestones</h2>{mil}""")
s=s.replace("def build_method(stats, inc):","""def gap_html(stats):
    g = stats.get('outcomes_gap')
    if not g: return ''
    ov = g['overall_volumes_ye_jun_2026']
    rows = ''
    for r in g['by_offence_group']:
        c, n = r['charged_summonsed_pct'], r['no_suspect_identified_pct']
        rows += f'<tr><th scope="row">{e(r["offence_group"].replace("of which: ", "&nbsp;&nbsp;- ") if False else r["offence_group"])}</th><td class="num">{c}%</td><td class="num">{n}%</td><td class="num">{r["evidential_difficulties_victim_not_supporting_pct"]}%</td><td class="bar"><span class="b-c" style="width:{c}%"></span><span class="b-n" style="width:{n}%"></span></td></tr>'
    return f'''<section class="gap"><h2 class="sec">The solved vs unsolved gap</h2>
<p class="big">Of <b>{ov["total_offences"]:,}</b> offences police recorded in England &amp; Wales in the year to June 2026, <b>{ov["charged_summonsed"]:,}</b> had resulted in a charge or summons and <b>{ov["no_suspect_identified"]:,}</b> were closed with <i>no suspect identified</i> (Home Office outcome 18).</p>
<p>The court sentencings in this archive are the <b>solved and prosecuted fraction</b>. Police appeals and Tier 3 video-evidence entries sit in the other columns: incidents where, when published, nobody had been charged.</p>
<div class="tblwrap"><table class="tbl gaptbl"><thead><tr><th>Offence group</th><th>Charged / summonsed</th><th>No suspect identified</th><th>Victim does not support action</th><th class="bar"><span class="lg b-c"></span> charged <span class="lg b-n"></span> no suspect</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="cap">{e(g["note"])} Source: <a href="{e(g["source_url"])}">{e(g["source"])}</a>.</p></section>'''

def build_method(stats, inc):""")
s=s.replace("""<li><b>Social media (discovery only):</b> posts on X or video platforms are only attached as video embeds to an entry that already has a Tier 1 or Tier 2 source. A social post alone is never published.</li></ol>""","""<li><b>Video evidence (Tier 3):</b> authentic footage of a real UK incident (CCTV, bodycam, dashcam or bystander video) published by a police force or an established newsroom, even where no arrest, charge or prosecution is known. These entries carry a status such as <i>no arrest or charge known when the footage was published</i>. Anonymous uploads, unverified reposts and anything that could be AI-generated or staged are excluded.</li>
<li><b>Social media (discovery only):</b> other posts on X or video platforms are used only to find leads; a private individual's post alone is never published.</li></ol>""")
s=s.replace("(f'<li>{e(f[\"publisher\"])}","(f'<li>{e(f[\"publisher\"])}")
open(p,'w').write(s)
print('patched')
