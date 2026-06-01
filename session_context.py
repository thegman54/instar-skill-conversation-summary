"""
Session context lookup — fetches session metadata from the gatekeeper.

The tool executor already communicates with the gatekeeper for tool
verification and call recording. This adds a session info lookup
so tools can access user_id, source, and conversation_id without
the gatekeeper needing any changes.
"""

import httpx
import structlog

log = structlog.get_logger()


async def get_session_context(session_id: str, gatekeeper_url: str) -> dict | None:
    """
    Fetch session metadata from the gatekeeper's admin API.

    Returns dict with user_id, source, conversation_id, or None on failure.
    """
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{gatekeeper_url}/api/sessions",
                timeout=5.0,
            )
            if resp.status_code != 200:
                log.warning("session_context_fetch_failed", status=resp.status_code)
                return None

            sessions = resp.json()
            for s in sessions:
                if s.get('id') == session_id:
                    return {
                        'session_id': s['id'],
                        'conversation_id': s.get('conversation_id', ''),
                        'source': s.get('source', ''),
                        'user_id': s.get('user_id', ''),
                    }

            log.warning("session_not_found", session_id=session_id)
            return None
    except Exception as e:
        log.error("session_context_error", error=str(e))
        return None


def parse_slug_from_context(context: dict) -> str:
    """
    Extract the slug from session context.

    RegisterABot sets user_id as "bot:slug" or "service:slug".
    Slack sets conversation_id as "slack:thread_ts".
    For other sources, slug defaults to the source name.
    """
    user_id = context.get('user_id', '')
    source = context.get('source', '')
    conversation_id = context.get('conversation_id', '')

    # RegisterABot: user_id is "kind:slug"
    if source == 'registerabot' and ':' in user_id:
        return user_id.split(':', 1)[1]

    # For other interfaces, use the source as the slug
    # (slack sessions are all from the same bot identity)
    return source or 'unknown'
