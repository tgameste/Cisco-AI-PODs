# Capability Catalog

Canonical MCP-parity capability catalog derived from:
- baseline: `internal/parity/reference-capability-baseline.json`
- registry: `internal/parity/registry.go`

Snapshot metadata:
- baseline version: `2026-02-24`
- source repository: `https://github.com/webex/webex-messaging-mcp-server`
- source reference: `d6810910aa5edcdb3e6d641d4c58bcb44312cb5f`
- source snapshot date: `2026-02-24`
- total capabilities: `52`

| Category | Capability ID | Method | Path | Path Params | Required Permissions Hint |
|----------|---------------|--------|------|-------------|----------------------------|
| messages | `create_message` | `POST` | `/messages` | `-` | - |
| messages | `list_messages` | `GET` | `/messages` | `-` | - |
| messages | `get_message_details` | `GET` | `/messages/{messageId}` | `messageId` | - |
| messages | `edit_message` | `PUT` | `/messages/{messageId}` | `messageId` | - |
| messages | `delete_message` | `DELETE` | `/messages/{messageId}` | `messageId` | - |
| messages | `list_direct_messages` | `GET` | `/messages/direct` | `-` | - |
| rooms | `create_room` | `POST` | `/rooms` | `-` | - |
| rooms | `list_rooms` | `GET` | `/rooms` | `-` | - |
| rooms | `get_room_details` | `GET` | `/rooms/{roomId}` | `roomId` | - |
| rooms | `update_room` | `PUT` | `/rooms/{roomId}` | `roomId` | - |
| rooms | `delete_room` | `DELETE` | `/rooms/{roomId}` | `roomId` | - |
| rooms | `get_room_meeting_details` | `GET` | `/rooms/{roomId}/meetingInfo` | `roomId` | - |
| teams | `create_team` | `POST` | `/teams` | `-` | admin scope typically required |
| teams | `list_teams` | `GET` | `/teams` | `-` | admin scope typically required |
| teams | `get_team_details` | `GET` | `/teams/{teamId}` | `teamId` | admin scope typically required |
| teams | `update_team` | `PUT` | `/teams/{teamId}` | `teamId` | admin scope typically required |
| teams | `delete_team` | `DELETE` | `/teams/{teamId}` | `teamId` | admin scope typically required |
| memberships | `create_membership` | `POST` | `/memberships` | `-` | - |
| memberships | `list_memberships` | `GET` | `/memberships` | `-` | - |
| memberships | `get_membership_details` | `GET` | `/memberships/{membershipId}` | `membershipId` | - |
| memberships | `update_membership` | `PUT` | `/memberships/{membershipId}` | `membershipId` | - |
| memberships | `delete_membership` | `DELETE` | `/memberships/{membershipId}` | `membershipId` | - |
| memberships | `create_team_membership` | `POST` | `/team/memberships` | `-` | team admin scope typically required |
| memberships | `list_team_memberships` | `GET` | `/team/memberships` | `-` | team admin scope typically required |
| memberships | `get_team_membership_details` | `GET` | `/team/memberships/{membershipId}` | `membershipId` | team admin scope typically required |
| memberships | `update_team_membership` | `PUT` | `/team/memberships/{membershipId}` | `membershipId` | team admin scope typically required |
| memberships | `delete_team_membership` | `DELETE` | `/team/memberships/{membershipId}` | `membershipId` | team admin scope typically required |
| people | `get_my_own_details` | `GET` | `/people/me` | `-` | - |
| people | `list_people` | `GET` | `/people` | `-` | - |
| people | `get_person_details` | `GET` | `/people/{personId}` | `personId` | - |
| people | `create_person` | `POST` | `/people` | `-` | org admin scope may be required |
| people | `update_person` | `PUT` | `/people/{personId}` | `personId` | org admin scope may be required |
| people | `delete_person` | `DELETE` | `/people/{personId}` | `personId` | org admin scope may be required |
| webhooks | `create_webhook` | `POST` | `/webhooks` | `-` | webhook management scopes required |
| webhooks | `list_webhooks` | `GET` | `/webhooks` | `-` | webhook management scopes required |
| webhooks | `get_webhook_details` | `GET` | `/webhooks/{webhookId}` | `webhookId` | webhook management scopes required |
| webhooks | `update_webhook` | `PUT` | `/webhooks/{webhookId}` | `webhookId` | webhook management scopes required |
| webhooks | `delete_webhook` | `DELETE` | `/webhooks/{webhookId}` | `webhookId` | webhook management scopes required |
| webhooks | `list_events` | `GET` | `/events` | `-` | event visibility depends on workspace permissions |
| webhooks | `get_event_details` | `GET` | `/events/{eventId}` | `eventId` | event visibility depends on workspace permissions |
| enterprise | `create_room_tab` | `POST` | `/room/tabs` | `-` | room tab management scope required |
| enterprise | `list_room_tabs` | `GET` | `/room/tabs` | `-` | room tab management scope required |
| enterprise | `get_room_tab_details` | `GET` | `/room/tabs/{id}` | `id` | room tab management scope required |
| enterprise | `update_room_tab` | `PUT` | `/room/tabs/{id}` | `id` | room tab management scope required |
| enterprise | `delete_room_tab` | `DELETE` | `/room/tabs/{id}` | `id` | room tab management scope required |
| enterprise | `create_attachment_action` | `POST` | `/attachment/actions` | `-` | attachment action permissions required |
| enterprise | `get_attachment_action_details` | `GET` | `/attachment/actions/{id}` | `id` | attachment action permissions required |
| enterprise | `list_ecm_folder` | `GET` | `/room/linkedFolders` | `-` | ECM integration permissions required |
| enterprise | `get_ecm_folder_details` | `GET` | `/room/linkedFolders/{id}` | `id` | ECM integration permissions required |
| enterprise | `create_ecm_folder` | `POST` | `/room/linkedFolders` | `-` | ECM integration permissions required |
| enterprise | `update_ecm_linked_folder` | `PUT` | `/room/linkedFolders/{id}` | `id` | ECM integration permissions required |
| enterprise | `unlink_ecm_linked_folder` | `DELETE` | `/room/linkedFolders/{id}` | `id` | ECM integration permissions required |
