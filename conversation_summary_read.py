"""
conversation_summary_read — query approved conversation summaries.

Same-slug scoping by default: the bot can only read summaries from
sessions on the same slug it's currently running as. This prevents
knowledge leaking from high-access slugs to low-access ones.

The owner can override this by granting cross-slug access via
grant metadata (allowed_slugs).
"""

import structlog

from ..base import BaseTool, ToolResult
from ..registry import register_tool

log = structlog.get_logger()


@register_tool
class ConversationSummaryReadTool(BaseTool):
    """Query approved conversation summaries scoped by slug."""

    @property
    def name(self) -> str:
        return "conversation_summary_read"

    @property
    def description(self) -> str:
        return (
            "Search approved conversation summaries from past sessions. "
            "Results are scoped to your current slug by default — you can only see "
            "summaries from sessions on the same bot persona. "
            "Filter by user, topic, project, or text search. "
            "Use this to understand what users have been working on and "
            "surface relevant context across conversations."
        )

    @property
    def input_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Text search across summaries. Optional.",
                },
                "user_id": {
                    "type": "string",
                    "description": "Filter by specific user. Optional.",
                },
                "topics": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by topics (matches ANY given tag).",
                },
                "projects": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by projects (matches ANY given project).",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum results. Default 20, max 100.",
                    "default": 20,
                },
            },
            "required": [],
        }

    @property
    def requires_grant_metadata(self) -> list[str]:
        return []  # allowed_slugs is optional

    def credential_keys(self) -> list[str]:
        return []

    async def execute(self, query: str = "", user_id: str = "",
                      topics: list[str] = None, projects: list[str] = None,
                      limit: int = 20, **kwargs) -> ToolResult:
        """Query approved conversation summaries."""
        from ...db import get_pool
        from .session_context import get_session_context, parse_slug_from_context

        pool = get_pool()
        if not pool:
            return ToolResult.fail("Database not available — conversation_summary skill requires database configuration")

        limit = min(max(1, limit), 100)
        topics = topics or []
        projects = projects or []

        # Determine slug scoping
        context = await get_session_context(self._session_id, self._gatekeeper_url)
        current_slug = parse_slug_from_context(context) if context else 'unknown'

        # Check for cross-slug access via grant metadata
        allowed_slugs_meta = self.get_grant_metadata('allowed_slugs')
        if allowed_slugs_meta and isinstance(allowed_slugs_meta, list):
            allowed_slugs = allowed_slugs_meta
        else:
            # Same-slug only by default
            allowed_slugs = [current_slug]

        try:
            async with pool.acquire() as conn:
                # Build query dynamically based on filters
                conditions = ["status = 'approved'", "slug = ANY($1::text[])"]
                params = [allowed_slugs]
                param_idx = 2

                if query:
                    conditions.append(f"summary ILIKE ${param_idx}")
                    params.append(f"%{query}%")
                    param_idx += 1

                if user_id:
                    conditions.append(f"user_id = ${param_idx}")
                    params.append(user_id)
                    param_idx += 1

                if topics:
                    conditions.append(f"topics && ${param_idx}")
                    params.append(topics)
                    param_idx += 1

                if projects:
                    conditions.append(f"projects && ${param_idx}")
                    params.append(projects)
                    param_idx += 1

                where = " AND ".join(conditions)
                sql = f"""
                    SELECT id, slug, source, user_id, user_label, summary,
                           topics, projects, created_at
                    FROM conversation_summaries
                    WHERE {where}
                    ORDER BY created_at DESC
                    LIMIT ${param_idx}
                """
                params.append(limit)

                rows = await conn.fetch(sql, *params)

            entries = [
                {
                    "id": row['id'],
                    "slug": row['slug'],
                    "source": row['source'],
                    "user_id": row['user_id'],
                    "user_label": row['user_label'],
                    "summary": row['summary'],
                    "topics": row['topics'],
                    "projects": row['projects'],
                    "created_at": row['created_at'].isoformat(),
                }
                for row in rows
            ]

            return ToolResult.ok({
                "current_slug": current_slug,
                "allowed_slugs": allowed_slugs,
                "count": len(entries),
                "entries": entries,
            })
        except Exception as e:
            log.error("conversation_summary_read_error", error=str(e))
            return ToolResult.fail(f"Failed to query conversation summaries: {e}")
