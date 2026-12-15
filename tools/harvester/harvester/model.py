"""The single in-memory shape every adapter emits."""
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Candidate:
    platform: str                 # x | youtube | tiktok | bluesky | reddit | dailymotion | mynewsdesk
    native_id: str                # platform post/video id
    url: str                      # canonical public URL of the post / video
    text: str                     # the post caption / video title + description, verbatim
    created_at: str               # ISO-8601 UTC of the post
    adapter: str                  # which adapter found it (for per-source precision)
    author_handle: str = ''
    author_name: str = ''
    author_followers: Optional[int] = None
    author_location: str = ''
    author_description: str = ''
    has_video: Optional[bool] = None     # adapter-level evidence that a video is attached
    media_keys: list = field(default_factory=list)   # provider media ids (X media keys, etc.)
    duration_s: Optional[int] = None
    poster: str = ''
    links: list = field(default_factory=list)        # outbound URLs in the post
    lang: str = ''
    sensitive: Optional[bool] = None
    geo_country: str = ''
    query_id: str = ''            # which query/feed arm produced it (bandit credit)
    channel_prior: float = 0.0    # adapter-supplied UK prior, e.g. UK police channel = 1
    official: bool = False        # published by a police force / CPS / NCA / BTP account
    via: str = ''                 # link-mining provenance (e.g. the article that embedded it)
    extra: dict = field(default_factory=dict)

    @property
    def key(self):
        return f'{self.platform}:{self.native_id}'

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        known = {k: d[k] for k in cls.__dataclass_fields__ if k in d}
        return cls(**known)
