from harvester import signals as s


def test_places_multiword_and_no_stopword_leak():
    strong, weak = s.place_hits('and the West Side Town Heath Road near Elephant and Castle in Hillingdon')
    assert strong == ['Elephant and Castle', 'Hillingdon']
    assert 'and' not in strong


def test_uk_vs_foreign():
    uk, _ = s.uk_score('Shoplifter caught at a Tesco in Peckham, Met Police called')
    us, _ = s.uk_score('NYPD officers chase suspect through the Bronx after $500 robbery')
    assert uk >= 3 and us < 0


def test_ambiguous_place_needs_support():
    w, _ = s.uk_score('Brawl in Birmingham')            # weak alone
    a, _ = s.uk_score('Brawl in Birmingham, Alabama')   # foreign wins
    b, _ = s.uk_score('Brawl in Birmingham city centre, West Midlands Police say')
    assert w < 3 and a < w and b >= 3


def test_incident_specific_vs_generic():
    assert s.incident_score('Man stabbed outside chicken shop')[0] >= 1.5
    assert s.incident_score('Cyber attack on energy grid explained')[0] < 1.5
    assert s.incident_score('Christmas Crime Prevention Calendar - Day 13: lock your car')[0] < 1.5


def test_exclusions():
    assert s.exclusions('graphic footage NSFL beheading') == ['gore/nsfw']
    assert 'sexual-offence (social clip)' in s.exclusions('woman sexually assaulted on bus, watch')
    assert s.exclusions('Do you recognise this man? Police appeal after a sexual assault on a train') == []
    assert s.exclusions('sexual assault suspect arrested', official=True) == []
    assert 'child victim (social clip)' in s.exclusions('schoolboy punched by bully outside gates')


def test_recycled_markers():
    assert s.recycled_markers('Throwback to the 2011 London riots')
    assert s.recycled_markers('Footage from 2019 resurfaces')
    assert not s.recycled_markers('Fight outside Greggs in Croydon today')
