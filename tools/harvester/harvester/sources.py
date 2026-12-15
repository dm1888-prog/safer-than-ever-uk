"""Source registry: who we listen to. Channel ids were resolved from public
YouTube @handle pages on 15 Dec 2026 and checked against the page title."""

# (channel_id, name, kind) kind: official = police/agency (Tier 1), news = UK newsroom (Tier 2)
YOUTUBE_CHANNELS = [
    ('UC2nzRhf7x6_-ShxGo39rzKg', 'Greater Manchester Police', 'official'),
    ('UC8Pgs99wBv7xM-oLUJlKj4Q', 'Merseyside Police', 'official'),
    ('UCtivGNq5jDK6_cTMC7IWPpg', 'Police Scotland', 'official'),
    ('UCyDA3tBwRWsYOSX-MdwhPmQ', 'British Transport Police', 'official'),
    ('UCwcS_SzqIT9Ze0KfcxiE5sA', 'National Crime Agency', 'official'),
    ('UC7Jbtj-ws3XAZnAjyxQuY6A', 'Avon and Somerset Police', 'official'),
    ('UCwA27wxar1D1mjAcOTFinIg', 'Lancashire Police', 'official'),
    ('UCkFw0ezL1rmlyuox6xuFAWQ', 'Northumbria Police', 'official'),
    ('UCT_Yy4FinvkmpEJzwuDRtJQ', 'Leicestershire Police', 'official'),
    ('UCI6ScnSIKZtvckHcYIYCENA', 'Derbyshire Constabulary', 'official'),
    ('UCRxQWXGF9rt1slob4GIWrsw', 'Gwent Police', 'official'),
    ('UCp-pEMRqM2y4NAdz-qtdoGw', 'Cheshire Police', 'official'),
    ('UCyRYEpJZmSmhztd32Jk8hsA', 'Cleveland Police', 'official'),
    ('UCtn23i-bnXF7fvXRAr3mOhQ', 'Staffordshire Police', 'official'),
    ('UC7ATj_GgQ2etbpItW-jB45Q', 'Hertfordshire Police', 'official'),
    ('UCAS8jGG2ISiSahxYPjqESfw', 'Norfolk Police', 'official'),
    ('UCg38c304XUhLr990TM0GniA', 'Northamptonshire Police', 'official'),
    ('UC5H6ukrzsLlKg9qXdW6YJKg', 'Surrey Police', 'official'),
    ('UC3v5g3AEn-Xh2jXbao9HD3g', 'Gloucestershire Constabulary', 'official'),
    ('UCiiPJ8nPUkCnYBi5SiTrCww', 'Cumbria Police', 'official'),
    ('UCX4ZHRgrnJxLoxFZJHwueMA', 'West Midlands Police', 'official'),
    ('UC2vYM--OklVcgOSb5SkuY4g', 'Essex Police', 'official'),
    ('UC33ojB2rFfV9zAzv2_6qPtQ', 'Police Service of Northern Ireland', 'official'),
    ('UCLixr4BBbPGNXFF_UN06-Cw', 'City of London Police', 'official'),
    ('UCq-QuOfyrD9Jdq9C2QZFwZw', 'Bedfordshire Police', 'official'),
    ('UCYnDoqy8XntWQ3w8w9WzG1Q', 'Cambridgeshire Police', 'official'),
    ('UCyFROvOGxmciWRfxeqd2qbA', 'North Yorkshire Police', 'official'),
    ('UCoMdktPbSTixAyNGwb-UYkQ', 'Sky News', 'news'),
    ('UC16niRr50-MSBwiO3YDb3RA', 'BBC News', 'news'),
    ('UCFQgi22Ht00CpaOQLtvZx2A', 'ITV News', 'news'),
    ('UC0vn8ISa4LKMunLbzaXLnOQ', 'GB News', 'news'),
    ('UCTrQ7HXWRRxr7OsOtodr2_w', 'Channel 4 News', 'news'),
    ('UCPgLNge0xqQHWM5B5EFH9Cg', 'The Telegraph', 'news'),
    ('UCIRYBXDze5krPDzAEOxFGVA', 'Guardian News', 'news'),
    ('UCw3fku0sH3qA3c3pZeJwdAw', 'Daily Mail', 'news'),
    ('UCPFSLlkwCqpy23jwYDwAPrg', 'Manchester Evening News', 'news'),
    ('UCGEIZdGkIYeU6FUwvkjCrIw', 'LBC', 'news'),
    ('UCshwRhftzkiov5wKR7M_LsQ', 'The Independent', 'news'),
    ('UC3EmxrWVl7K8xBH_UVIWY4Q', 'The Mirror', 'news'),
    ('UCXtdkietOoj4BrTOGQfXp6g', 'Birmingham Live', 'news'),
    ('UCoNQiV6DYBWMP2kggpzc87A', 'Liverpool Echo', 'news'),
    ('UC8o7N2ieDWJyzsdnF6tAUmg', 'Wales Online', 'news'),
    ('UCBwejc-awS-mANgrkHQ5-6A', 'BBC London', 'news'),
    ('UCtHWi_Mwj_Bu7TT1SjaI5Gw', 'STV News', 'news'),
    ('UCSV4I2F4xKsYFondKxQXVLw', 'Belfast Live', 'news'),
    ('UCEFV8PpoPi8NI2kyjdkEmoA', 'Daily Record', 'news'),
    ('UCmpTUknG47adVe5QSeufRBQ', 'The Times', 'news'),
    ('UCVvy6AXrilIVk3_jHq1eTPw', 'Humberside Police', 'official'),
    ('UCwqa1RFXDoV1a-fdoeZtMOA', 'KMTV Kent', 'news'),
    ('UCG1r0UO3thU1BVk7pU8R4ug', 'Bristol Live', 'news'),
    ('UCeN26vMg2MRv6vTMNLyRRjg', 'Leeds Live', 'news'),
    ('UCEAQe206WkjjYxjVFsz_yEQ', 'Nottinghamshire Live', 'news'),
    ('UC3zY6o1tzpx160hAQhJ-YNA', 'Chronicle Live', 'news'),
    ('UCch_rm1vwjs1NYCHid5ZI3g', 'Northern Echo', 'news'),
    ('UCCuPqu2QrmYOtvCSwP26log', 'Yorkshire Live', 'news'),
    ('UCBzDuhek3TVaxO57xtkBSKQ', 'LancsLive', 'news'),
    ('UC_MA1Umd5CLfvpF4motQcCw', 'Plymouth Live', 'news'),
    ('UCRTlNgZHM7ZV3jddfzXMWOQ', 'LeicestershireLive', 'news'),
    ('UCxtR8iQ5W7AD0c3fEaQ21_w', 'CoventryLive', 'news'),
    ('UCCPh8cDYeIMxpjIcOfY1Naw', 'MyLondon', 'news'),
    ('UCIR8wG-C-NLKbUr9m5nXUJw', 'Derbyshire Live', 'news'),
    ('UC8DDYNnDrXYKSsVJ58rUumw', 'Belfast Telegraph', 'news'),
    # UK-only social aggregators (Tier 3): every upload is UK street/road footage
    ('UCwONzANTGhD9I4WCRTChMMg', 'Street Crime UK', 'aggregator'),
    ('UCeWxassYM2Wwx9Er8yEzGUA', 'UK Cop Humour', 'aggregator'),
    ('UC86ExZTpnHYftiPWVBCCIbA', 'Dash Cam UK', 'aggregator'),
]

# Official X accounts (lowercase). Used for the official flag and the police-video queries.
OFFICIAL_X = {h.lower() for h in """metpoliceuk MPSRTPC MPSTraffic gmpolice WMPolice WestYorksPolice SYPOfficial NYorksPolice MerseyPolice
LancsPolice CheshirePolice CumbriaPolice NorthumbriaPol DurhamPolice ClevelandPolice Humberbeat LincsPolice NottsPolice DerbysPolice
leicspolice NorthantsPolice StaffsPolice WarksPolice WMerciaPolice ThamesVP HantsPolice sussex_police SurreyPolice kent_police
EssexPoliceUK HertsPolice bedspolice CambsCops NorfolkPolice SuffolkPolice ASPolice Glos_Police wiltshirepolice dorsetpolice DC_Police
DyfedPowys GwentPolice swpolice NWPolice policescotland PoliceServiceNI BTP NCA_UK CPSUK CityPolice IOPC_Help""".split()}

# Social aggregator accounts seeded from the archive (count of accepted clips = prior precision evidence).
SEED_X = {'CrimeLdn': 13, 'UB1UB2': 11, 'StreetCrimeUK': 10, 'LondonStreetsGB': 9, 'YappAppLtd': 6, 'Notguiltytv': 6,
          'britishshithole': 4, 'csi_london': 4, 'TheNatGB': 2, 'ExxAlerts': 1, 'RestoreOldham': 1, 'UKDispatch_': 1,
          'Glasgow_Times': 1, 'GHRSussexKent': 1, 'SubxNews': 1, 'britmatters': 1, 'sov_media': 1, '5Pillarsuk': 1}

SUBREDDITS = ['unitedkingdom', 'london', 'manchester', 'glasgow', 'Scotland', 'northernireland', 'birmingham', 'Leeds', 'liverpool',
              'bristol', 'ukcrime', 'PoliceUK', 'CasualUK', 'drivingUK', 'UKDashCam', 'CyclingUK', 'sheffield', 'nottingham',
              'cardiff', 'edinburgh', 'NewcastleUponTyne', 'Brighton', 'leicester', 'coventry', 'ukpolitics', 'GreatBritishMemes']
UK_SUBS = {s.lower() for s in SUBREDDITS} - {'ukpolitics', 'greatbritishmemes'}

# R6: UK press / police accounts on Bluesky (verified handles where Bluesky shows a check; found with actor search 15 Dec 2026)
BLUESKY_HANDLES = {'news.sky.com': 'news', 'itvnews.bsky.social': 'news', 'lbc.co.uk': 'news', 'theguardian.com': 'news',
                   'channel4news.bsky.social': 'news', 'manchestereveningnews.co.uk': 'news', 'liverpoolecho.co.uk': 'news',
                   'itvanglia.bsky.social': 'news', 'glos-police.bsky.social': 'official'}

BLUESKY_QUERIES = [
    'police footage', 'CCTV police appeal', 'dashcam', 'stabbing', 'arrested video', 'Met Police video',
    'shoplifter', 'phone snatch', 'disorder police', 'police bodycam UK',
    'stabbing London', 'arrested footage', 'CCTV released', 'jailed CCTV', 'dashcam UK', 'police chase UK', 'ram raid', 'shoplifting video', 'Met Police arrest', 'Police Scotland']

DAILYMOTION_QUERIES = ['police', 'CCTV', 'stabbing', 'arrested', 'crash', 'robbery', 'court', 'riot']

BING_NEWS_QUERIES = [
    'video shows police UK', 'CCTV footage police appeal', 'shocking footage police', 'moment police arrest video',
    'dashcam footage police', 'footage shows brawl', 'shoplifter video', 'phone snatcher footage',
    'bodycam footage police UK', 'video emerged stabbing', 'disorder footage police', 'video shows thieves',
]
