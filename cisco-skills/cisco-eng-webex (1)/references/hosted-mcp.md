# Hosted Webex MCP access

Use this route when the plugin cannot perform the requested operation and your team has an approved hosted Webex MCP. Obtain its endpoint, identity and credential through your team’s supported configuration. The bundled client uses that explicitly configured deployment.

## Already attached in the chat

Find the actual hosted tools, e.g. `get_my_details`, `get_direct_messages`, `send_message`, `create_meeting`, `list_memberships`. Read current tool input schemas. Verify the acting account before a write. Do not infer a tool's schema from the plugin: hosted names/arguments differ, e.g. `room_id`, `person_email`, `meeting_id`, `max_results`.

`get_direct_messages(person_email=EXACT_VERIFIED_EMAIL, max_results=20)` needs no room ID. `send_message` accepts exactly the reviewed destination and text/markdown. `send_file(file_path=...)` reads a path on the **server host**, not on the current ADS or Mac. If a file post is requested, stage only the approved attachment privately on the server and verify its hash before final review/execution. Never assume the two hosts share a path.

## Runtime client when chat tools are absent

The bundled Python 3.9+ standard-library client speaks authenticated Streamable HTTP MCP; no Codex restart or SDK installation is needed for this **terminal route**. It does not attach native tools to the running chat or modify Codex configuration.

Prepare a current-user private configuration file, mode 0600, outside the skill:

```json
{
  "url": "https://approved-webex-mcp.example/mcp",
  "token_file": "/absolute/private/path/hosted-mcp-token",
  "expected_email": "current-user@example.com"
}
```

On the deployment owner's own host, the bearer credential is that deployment's `WEBEX_MCP_SERVER_TOKEN`: set `token_env` to it and supply only that one variable to the client process from the deployment's private environment file, without printing it. On the server host itself, `http://127.0.0.1:<port>/mcp` reaches the server without `allow_insecure_http`.

`token_env` can name an already provisioned environment variable instead of token_file. The hosted MCP bearer credential is distinct from Webex OAuth credentials. Obtain it through the server owner's approved private setup, never by scraping documentation or copying a plugin token. Do not automatically read another account's secret stores. Use HTTPS or a permitted encrypted tunnel for a remote connection. TLS verification stays enabled and redirects are rejected.

```sh
python3 scripts/hosted_mcp.py --config PRIVATE_CONFIG doctor
python3 scripts/hosted_mcp.py --config PRIVATE_CONFIG tools --tool send_message
python3 scripts/hosted_mcp.py --config PRIVATE_CONFIG call --tool get_direct_messages --arguments-file PRIVATE_ARGS --summary
```

Global `--config` and `--output` options precede the command. Set `WEBEX_MCP_CONFIG` instead of `--config` for repeated use. The script otherwise checks `~/.config/codex-services/webex-mcp.json`. Arguments are structured JSON in a private file. Read tool results contain task data; `--summary` returns only counts/metadata for capability checks. Use `--output NEW_PRIVATE_FILE` when full evidence is necessary.

Before a write, prepare `call --tool TOOL --arguments-file FILE --plan`. Show exact values to the user and get final approval. After approval execute with `--execute --approved-sha256 HASH_FROM_PLAN`. The hash binds endpoint, expected acting identity, tool and exact arguments; it is an execution guard, not a substitute for the human's reply. Writes require configured expected_email and a matching `get_my_details` read. The client saves a private intent/outcome and blocks replay of the same change. `--operation-key` identifies a genuinely separate approved action; never change it to evade an uncertain attempt; resolve an uncertain result from service readback before deliberately starting a separately approved operation. It never retries an MCP write dispatch automatically; reconcile uncertain service outcomes even when the server has its own API handling.

## Persistent native Codex registration

Codex stores host/user entries in `~/.codex/config.toml`; trusted project entries can use `.codex/config.toml`. Once configured, the entry remains until removed/changed, but credentials, service/network access and policy still apply. Sharing a home directory can share configuration across ADS, while process environments can differ.

A deployment-time example using a secret already provisioned in the Codex host's environment:

```sh
codex mcp add webex-hosted --url ACTUAL_ENDPOINT --bearer-token-env-var WEBEX_MCP_SERVER_TOKEN
```

Equivalent transport fields:

```toml
[mcp_servers.webex-hosted]
url = "https://approved-webex-mcp.example/mcp"
bearer_token_env_var = "WEBEX_MCP_SERVER_TOKEN"
```

Do not paste the secret into TOML, CLI arguments or skill files. A variable exported in one terminal is not automatically inherited by the desktop/app-server process. Supply it through the approved environment/credential setup for the host that makes the MCP connection. This server's bearer guard does not implement an MCP OAuth login; `codex mcp login` is not its token-issuance method.

Adding a config entry is persistent configuration, not just chat memory. Apply it only in an authorized setup/deployment step after reviewing the exact endpoint/auth reference and restart effect. Check `codex mcp --help` on that host; inspect config without printing raw credentials. The desktop documents saving then **Restart**; a new session may be required. Confirm actual tool exposure with `/mcp` in the client; never promise arbitrary mid-turn hot attachment. The runtime client above can complete an otherwise authorized task without changing live configuration.

Official sources checked for this workflow: [Codex MCP configuration](https://learn.chatgpt.com/docs/extend/mcp#connect-codex-to-an-mcp-server), [MCP developer commands](https://learn.chatgpt.com/docs/developer-commands#codex-mcp).

## Result handling

A saved call result is `{"ok", "tool", "result"}`. The records are in `result.structuredContent` (lists under `items`); `result.content[0].text` carries the same data as JSON text. There is no message search tool: to find a topic across spaces, list recently active rooms (`list_rooms` with `sort_by: lastactivity`) and read a bounded page of each with `list_messages`, saying how many rooms and messages were covered.

Read only the returned items; hosted list wrappers can return a single provider page. Do not label a max-limited result complete. For exhaustive room/message search prefer the plugin's pagination or deliberately page using verified API-supported inputs and observed cursors. A numeric error from hosted meeting-summary parsing is not a summary; use the plugin's supported artifact read and preserve a legitimate no-summary result. Administration/calling tools remain subject to role, license and account permissions.


