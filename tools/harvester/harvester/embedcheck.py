"""Prove each accepted clip plays in the platform's official embed. Returns
(ok, embed_url, embed_type, provider, check_note)."""
from . import enrich, net


def check(c):
    p = c.platform
    if p == 'x':
        d = enrich.x_syndication(c.native_id)
        if not d.get('ok'):
            return False, None, 'x', 'x', d.get('reason', 'syndication failed')
        if not d.get('has_video'):
            return False, None, 'x', 'x', 'no video in embed data' + (' (gif only)' if d.get('gif_only') else '')
        if d.get('availability') and str(d['availability']).lower() != 'available':
            return False, None, 'x', 'x', f"video availability {d['availability']}"
        # carry hydrated media ids / poster for repost detection and the card
        c.media_keys = sorted(set((c.media_keys or []) + d.get('media_ids', [])))
        c.poster = c.poster or d.get('poster', '')
        c.duration_s = c.duration_s or d.get('duration_s')
        return True, None, 'x', 'x', 'X syndication tweet-result: public, mediaDetails type=video'
    if p == 'youtube':
        d = enrich.youtube_oembed(c.native_id)
        if not d.get('ok'):
            return False, None, 'youtube', 'youtube', d.get('reason')
        return True, f'https://www.youtube-nocookie.com/embed/{c.native_id}', 'youtube', 'youtube', 'YouTube oEmbed 200 (embedding allowed)'
    if p == 'tiktok':
        d = enrich.tiktok_oembed(c.url)
        if not d.get('ok'):
            return False, None, 'iframe', 'tiktok', d.get('reason')
        return True, f'https://www.tiktok.com/embed/v2/{c.native_id}', 'iframe', 'tiktok', 'TikTok oEmbed 200'
    if p == 'bluesky':
        d = enrich.bsky_oembed(c.url)
        did = (c.extra or {}).get('did')
        if not d.get('ok') or not did:
            return False, None, 'iframe', 'iframe', f"bluesky oembed {d.get('status')}"
        return True, f'https://embed.bsky.app/embed/{did}/app.bsky.feed.post/{c.native_id}', 'iframe', 'iframe', 'Bluesky oEmbed 200 (native video post)'
    if p == 'dailymotion':
        d = enrich.dailymotion_check(c.native_id)
        if not d.get('ok'):
            return False, None, 'iframe', 'dailymotion', d.get('reason')
        return True, f'https://www.dailymotion.com/embed/video/{c.native_id}', 'iframe', 'dailymotion', 'Dailymotion API allow_embed=true, public'
    if p == 'mynewsdesk':
        player = (c.extra or {}).get('player')
        if not player:
            return False, None, 'iframe', 'mynewsdesk', 'no player url'
        r = net.get(player, tries=1)
        xfo = (r.headers or {}).get('X-Frame-Options', '') if hasattr(r, 'headers') else ''
        ok = r.status == 200 and 'deny' not in xfo.lower()
        return ok, player if ok else None, 'iframe', 'mynewsdesk', f'player HTTP {r.status}' + (f' XFO={xfo}' if xfo else '')
    if p == 'reddit':
        # R6: Reddit's official oEmbed answers from this box (JSON/RSS/embed.reddit.com do not). Verified = oEmbed 200 with the
        # post's blockquote, + the post is a native Reddit video, + Arctic Shift's copy is not removed/deleted/NSFW.
        if not c.has_video:
            return False, None, 'iframe', 'reddit', 'not a native reddit video'
        d = enrich.reddit_oembed(c.url)
        if not d.get('ok'):
            return False, None, 'iframe', 'reddit', f"reddit oEmbed {d.get('status')}"
        p = enrich.arctic_post(c.native_id) or {}
        if p.get('removed_by_category') or p.get('over_18') or (p.get('author') == '[deleted]'):
            return False, None, 'iframe', 'reddit', f"removed/deleted/nsfw on Arctic Shift ({p.get('removed_by_category')})"
        return True, None, 'iframe', 'reddit', 'Reddit oEmbed 200 (official embed blockquote); native v.redd.it video; not removed per Arctic Shift'
    return False, None, 'link', '', 'unknown platform'
