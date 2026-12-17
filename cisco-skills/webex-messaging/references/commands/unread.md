# `api unread`

Unread tracking helpers based on local room-level read pointers.

## State File

Default:

```bash
~/.config/webex-teams-cli/unread-state.json
```

Override:

```bash
export WEBEX_UNREAD_STATE_FILE="/path/to/unread-state.json"
```

## Commands

### Summary

```bash
scripts/webex-teams-cli api unread summary [--maxRooms 100] [--maxMessagesPerRoom 200] [--bootstrapMissing=true] [--format table|json]
```

- Scans rooms and reports unread counts.
- With `--bootstrapMissing=true` (default), missing room pointers are initialized to current room activity.

### List

```bash
scripts/webex-teams-cli api unread list --roomID <room-id> [--maxMessages 100] [--bootstrapMissing=false] [--format table|json]
```

- Returns unread messages for one room since last read pointer.

### Mark One Room Read

```bash
scripts/webex-teams-cli api unread mark-read --roomID <room-id> [--messageID <message-id>] [--format table|json]
```

- Without `--messageID`, marks read at latest room message.
- With `--messageID`, sets the read watermark at that message.

### Mark All Rooms Read

```bash
scripts/webex-teams-cli api unread mark-all-read [--maxRooms 100] [--format table|json]
```

- Sets room read pointers using room activity timestamps.

## Examples

```bash
# first pass: baseline pointers and summary
scripts/webex-teams-cli api unread summary --format table

# inspect one room's unread items
scripts/webex-teams-cli api unread list --roomID '<room-id>' --maxMessages 20 --format json

# clear unread in one room
scripts/webex-teams-cli api unread mark-read --roomID '<room-id>'
```
