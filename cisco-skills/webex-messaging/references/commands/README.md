# What This Skill Can Do

This skill helps with three broad kinds of Webex work:

- Understand messaging activity in rooms and direct spaces.
- Pull useful context from meetings, recordings, and transcripts.
- Check and use the underlying Webex messaging capabilities when deeper API coverage is needed.

Use this page as a human-readable overview of what the skill can help you accomplish.
For authentication flow diagrams and the AI Essentials OAuth threat model, see `../auth-flow-threat-model.md`.

## Common Things You Can Ask For

You can use this skill to:

- Find rooms, inspect messages, and understand unread activity.
- Search for past meetings by topic and pull the AI summary.
- Search recordings when you only know the meeting theme or title.
- Download transcripts for follow-up analysis or quoting.
- Build a compact context bundle with summaries and transcripts for a topic.
- Confirm whether a specific Webex messaging capability exists and run it when needed.

## Capability Areas

### Messaging And Room Analysis

This skill can help you understand what is happening in Webex spaces, not just list raw API endpoints.

Typical outcomes:

- Discover rooms relevant to a team, project, or incident.
- Review messages in a room.
- Check unread activity and summarize what needs attention.
- Explore available messaging operations before running one directly.

### Meetings

This skill can help you find past meetings and pull the useful parts without manually digging through Webex.

Typical outcomes:

- Search for a meeting by topic, title, or summary text.
- List meetings with filters.
- Retrieve the AI summary for a specific meeting.

### Recordings

This skill can help when the useful artifact is a recording rather than the meeting object itself.

Typical outcomes:

- Search recordings by title or topic.
- Inspect a recording to find related meeting and transcript details.
- Pull the AI summary associated with a recording.

### Transcripts

This skill can help you move from "there was a meeting about this" to actual text you can read, search, or analyze.

Typical outcomes:

- List transcripts available for a meeting.
- Download transcript text for review, quoting, or downstream processing.

### Topic-Based Context Bundles

This is the best fit when you want the skill to gather meeting context for a topic in one pass.

Typical outcomes:

- Search for meetings or recordings related to a query.
- Collect the most relevant summaries and transcripts together.
- Prepare a reusable bundle for incident review, project catch-up, or briefing prep.

### Authentication And Setup

Before the skill can do anything useful, it needs valid Webex authentication.

Use this when you need to:

- Set up OAuth or a personal access token.
- Confirm whether the current auth state is healthy.
- Troubleshoot credential issues safely without exposing secrets.

## If You Are Not Sure Where To Start

- If you want messages, rooms, or unread state, use this skill for messaging and room analysis.
- If you want a past conversation in meeting form, use it for meeting search and meeting summaries.
- If you want a recording, associated summary, or transcript trail, use it for recording discovery and transcript retrieval.
- If you want actual meeting text, use it to list and download transcripts.
- If you want a topic briefing assembled automatically, use it for topic-based context bundles.
- If nothing works yet, use it to check or set up Webex authentication.
