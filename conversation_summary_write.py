"""
conversation_summary_write — bot summarizes a session for cross-session intelligence.

The bot calls this at the end of (or during) a conversation to record
what was discussed. Summaries go into 'pending' state and must be
approved by the owner before they're queryable.

Session context (user_id, source, slug) is auto-detected from the
gatekeeper — the bot only needs to provide the summary content.
"""

import structlog

from ..base import BaseTool, ToolResult
from ..registry import register_tool

log = structlog.get_logger()


@register_tool
class ConversationSummaryWriteTool(BaseTool):
    """Summarize a conversation session for cross-session intelligence."""

    @property
    def name(self) -> str:
        return "conversation_summary_write"

    @property
    def description(self) -> str:
        return (
            "Summarize the current conversation for long-term cross-session intelligence. "
            "Call this to record what was discussed, what the user is working on, "
            "and any details that might be relevant to other users or future sessions. "
            "The summary goes to pending status — the owner must approve it before "
            "other sessions can see it. Session context (who, which slug) is auto-detected."
        )

    @property
    def input_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "summary": {
                    "type": "string",
                    "description": "Concise summary of the conversation — what was discussed, what the user is working on, key decisions or outcomes.",
                },
                "topics": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Topic tags for searchability (e.g., ['auth', 'middleware', 'refactor']).",
                },
                "projects": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project identifiers mentioned (e.g., ['backend-api', 'user-service']).",
                },
                "user_label": {
                    "type": "string",
                    "description": "Human-friendly name for the user if known (e.g., 'Joe', 'Jim from frontend').",
                },
            },
            "required": ["summary"],
        }

    def credential_keys(self) -> list[str]:
        return []

    async def execute(self, summary: str, topics: list[str] = None,
                      projects: list[str] = None, user_label: str = "", **kwargs) -> ToolResult:
        """Submit a conversation summary for approval."""
        from ...db import get_pool
        from .session_context import get_session_context, parse_slug_from_context

        pool = get_pool()
        if not pool:
            return ToolResult.fail("Database not available — conversation_summary skill requires database configuration")

        topics = topics or []
        projects = projects or []

        # Auto-detect session context from gatekeeper
        context = await get_session_context(self._session_id, self._gatekeeper_url)

        if context:
            slug = parse_slug_from_context(context)
            source = context.get('source', 'unknown')
            user_id = context.get('user_id', 'unknown')
        else:
            # Fallback — still record it, just with less metadata
            slug = 'unknown'
            source = 'unknown'
            user_id = 'unknown'

        try:
            async with pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    INSERT INTO conversation_summaries
                        (session_id, slug, source, user_id, user_label, summary, topics, projects)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    RETURNING id, status
                    """,
                    self._session_id, slug, source, user_id, user_label,
                    summary, topics, projects,
                )

            log.info("conversation_summary_submitted",
                     id=row['id'], slug=slug, user_id=user_id, topics=topics)
            return ToolResult.ok({
                "id": row['id'],
                "status": row['status'],
                "slug": slug,
                "user_id": user_id,
                "message": "Session summary submitted for approval.",
            })
        except Exception as e:
            log.error("conversation_summary_write_error", error=str(e))
            return ToolResult.fail(f"Failed to submit conversation summary: {e}")
