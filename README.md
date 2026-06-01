# Instar Skill: Conversation Summary

A [Project Instar](https://github.com/thegman54/project-instar) skill that gives your bot cross-session intelligence. The bot summarizes conversations as they happen, the owner approves summaries, and the bot can query approved summaries to surface relevant context across users and sessions.

## Use Case

Your bot talks to many users across many sessions. Without this skill, each session is isolated — the bot has amnesia. With it, the bot builds institutional memory:

- **Developer A** tells the bot they're refactoring the auth middleware
- **Developer B** asks the bot about a login bug
- The bot queries summaries, finds Developer A's work, and warns Developer B about the upcoming breaking change

Summaries are scoped by **slug** (bot persona) so knowledge doesn't leak between access tiers.

## Tools

| Tool | Permission Level | Description |
|---|---|---|
| `conversation_summary_write` | Write | Bot records a session summary (goes to pending) |
| `conversation_summary_read` | Read | Bot queries approved summaries with filters |

## Data Model

Each summary captures:

| Field | Description |
|---|---|
| `session_id` | Links to the original session |
| `slug` | Which bot persona generated the summary |
| `source` | Interface origin (slack, registerabot, zoom) |
| `user_id` | Who was in the conversation |
| `user_label` | Human-friendly name if known |
| `summary` | Bot-generated session summary |
| `topics` | Searchable topic tags (array) |
| `projects` | Project identifiers mentioned (array) |
| `status` | pending → approved/rejected by owner |

## Slug Scoping

By default, `conversation_summary_read` only returns summaries from sessions on the **same slug** the bot is currently running as. This prevents knowledge leaking from high-access slugs to low-access ones.

To enable cross-slug visibility, add `allowed_slugs` to the grant metadata:

```yaml
allowed_slugs:
  - my-bot-backend
  - my-bot-frontend
```

## Approval Workflow

1. Bot calls `conversation_summary_write` at the end of a session
2. Summary goes to **pending** status
3. Owner reviews in the Admin UI (Summaries page)
4. Owner approves or rejects
5. Only **approved** summaries are returned by `conversation_summary_read`

## Session Context

The write tool auto-detects session context (user_id, source, slug) by querying the gatekeeper's session API. The bot only needs to provide the summary content, topics, and projects.

## Requirements

- **Database**: Requires `database: true` — creates `conversation_summaries` table via migration
- **Gatekeeper access**: Tool executor must be able to reach the gatekeeper's `/api/sessions` endpoint for session context lookup

## Installation

Upload as a zip via the Project Instar Admin UI, or clone into your tool executor's `tools/` directory.

```bash
git clone https://github.com/thegman54/instar-skill-conversation-summary.git tools/conversation_summary
```

## License

MIT
