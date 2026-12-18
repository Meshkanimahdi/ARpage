# Instagram container creation with AI disclosure, and label read-back (RUNBOOK V2.3, §0000 rule 0).
# Load in the Composio workbench the same way as analytics.py (exec of this file's text); needs proxy_execute.
#   ev = create_container('reel', {'media_type': 'REELS', 'video_url': url, 'cover_url': cover, 'caption': cap, 'share_to_feed': True})
#   ... publish ev['container_id'] with INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH as before ...
#   rb = label_readback(media_id)        # after the publish is verified; rb['is_ai_generated'] must be True
# Kinds: reel, story, carousel_parent get is_ai_generated=true; carousel_child never carries it (Instagram changelog
# 2026-06-22: «For carousels, set is_ai_generated on the carousel container only»).
import datetime as _dt

LABELLED = ('reel', 'story', 'carousel_parent')
_URL_KEYS = ('video_url', 'image_url', 'cover_url')


def _body(r):
    if isinstance(r, dict) and isinstance(r.get('data'), dict) and ('id' in r['data'] or 'error' in r['data']):
        return r['data']
    return r or {}


def redact(fields):
    """Request as it may be logged: media URLs cut to scheme+host, caption to its length."""
    out = {}
    for k, v in fields.items():
        if k in _URL_KEYS and isinstance(v, str):
            out[k] = '/'.join(v.split('?')[0].split('/')[:3]) + '/<redacted>'
        elif k == 'caption':
            out[k] = f'<{len(v)} chars>'
        else:
            out[k] = v
    return out


def create_container(kind, fields):
    if kind not in LABELLED + ('carousel_child',):
        raise ValueError('kind must be reel, story, carousel_parent or carousel_child')
    body = dict(fields)
    if kind in LABELLED:
        body['is_ai_generated'] = True
    else:
        body.pop('is_ai_generated', None)
    r, err = proxy_execute('POST', '/me/media', 'instagram', body=body)
    b = _body(r)
    ev = {'kind': kind, 'request_redacted': redact(body), 'created_utc': _dt.datetime.utcnow().isoformat(timespec='seconds') + 'Z',
          'container_id': b.get('id'), 'error': (str(err)[:300] if err else None) or (str(b.get('error'))[:300] if b.get('error') else None)}
    if kind in LABELLED and not body.get('is_ai_generated'):
        ev['error'] = 'disclosure field missing from the request'
    return ev


def label_readback(media_id):
    """Read the label from the PUBLISHED media id (a container id is not proof)."""
    r, err = proxy_execute('GET', f'/{media_id}', 'instagram', query_params={'fields': 'id,is_ai_generated,permalink,timestamp,media_product_type'})
    b = _body(r)
    return {'media_id': str(media_id), 'is_ai_generated': b.get('is_ai_generated'), 'permalink': b.get('permalink'),
            'published_utc': b.get('timestamp'), 'product_type': b.get('media_product_type'),
            'checked_utc': _dt.datetime.utcnow().isoformat(timespec='seconds') + 'Z',
            'error': (str(err)[:300] if err else None) or (str(b.get('error'))[:300] if b.get('error') else None)}


def publish_once(item, kind, fields, save, create=None, publish=None, find_live=None, readback=None):
    """Publish one item at most once (RUNBOOK V3.4, 2.5). `item` is the slot file's dict for it; `save()` persists the slot
    file after every step. A lost answer or a repeated task is reconciled against the live feed, never sent again."""
    create = create or create_container
    readback = readback or label_readback
    item.setdefault('incidents', [])

    def label(mid):
        try:
            rb = readback(mid)
            if not isinstance(rb,dict): raise ValueError()
        except Exception as exc:
            rb = {'error':type(exc).__name__, 'is_ai_generated':None}
        item['label_state'] = ('VERIFIED' if rb.get('is_ai_generated') is True and not rb.get('error') else 'INCIDENT')
        item.setdefault('ai_label', {})['readback'] = rb
        if kind in LABELLED and (rb.get('error') or rb.get('is_ai_generated') is not True) and 'AI_LABEL_INCIDENT' not in item['incidents']:
            item['incidents'].append('AI_LABEL_INCIDENT')
        save()
        return item

    def reconcile():
        mid = find_live(item) if find_live else None
        if mid:
            item.update(media_id=str(mid), status='PUBLISHED', reconciled=True); save()
            return label(mid)
        item['status'] = 'NEEDS_RECONCILIATION'
        if 'PUBLISH_RESULT_UNKNOWN' not in item['incidents']: item['incidents'].append('PUBLISH_RESULT_UNKNOWN')
        save()
        return item

    if item.get('status') == 'PUBLISHED' and item.get('media_id'):
        if kind in LABELLED and item.get('label_state') != 'VERIFIED':
            return label(item['media_id'])
        return item
    if item.get('status') in ('PUBLISH_SENT', 'NEEDS_RECONCILIATION'):
        return reconcile()
    if not item.get('container_id'):
        ev = create(kind, fields)
        item['ai_label'] = {'request': ev}
        if ev.get('error') or not ev.get('container_id'):
            item['status'] = 'FAILED_CONTAINER'; save()
            return item
        item.update(container_id=ev['container_id'], status='CONTAINER'); save()
    item['status'] = 'PUBLISH_SENT'; save()
    try:
        r = publish(item['container_id'])
    except Exception as e:
        item['publish_error'] = str(e)[:200]
        r = None
    mid = (r or {}).get('id')
    if not mid:
        return reconcile()
    item.update(media_id=str(mid), status='PUBLISHED'); save()
    return label(mid)
