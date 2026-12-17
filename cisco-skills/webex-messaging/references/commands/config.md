---
command-template: webex-teams-cli config {args}
nix-shell: git+https://wwwin-github.cisco.com/ai-essentials/connectors?ref=refs/tags/webex-teams-cli/v2.2.0&dir=webex-teams-cli
verify: webex-teams-cli config --show
---

# config - Authenticate with Webex

Run the interactive auth setup. It lets the user choose AI Essentials OAuth, a personal OAuth app, or PAT.
For the AI Essentials OAuth app, the connector retrieves the shared OAuth client secret from the protected well-known endpoint using Cisco client-certificate authentication and saves it to the credential store.
For a personal OAuth app, the connector asks for the user's own client ID and client secret.

## Usage

```bash
skills config webex-messaging
skills config webex-messaging --instance pat --show
```

This runs `webex-teams-cli config`. Arguments passed through `skills config webex-messaging` are config-command options; use `--instance <name>` here for setup/status, and put global `--instance <name>` before other `webex-teams-cli` subcommands.

`webex-teams-cli config`:

1. Prompts for auth mode selection: AI Essentials OAuth, personal OAuth app, or PAT
2. In AI Essentials OAuth mode, retrieves the client secret through Cisco certificate authentication
3. In personal OAuth mode, prompts for the user's own client ID and client secret
4. Shows a URL and device code
5. You open the URL in a browser and enter the code
6. CLI receives tokens automatically

If the AI Essentials endpoint is unreachable, Cisco VPN may be required; if it still fails, check service, DNS, and proxy reachability.
If macOS Cisco client-certificate authentication is unavailable, ask `thombeck` for the current fallback path.

## Direct OAuth Shortcut

If you want the direct OAuth flow without the selector, run:

```bash
scripts/webex-teams-cli login
```

## Status Check

```bash
scripts/webex-teams-cli config --show
scripts/webex-teams-cli oauth status
```

## Credential Store

The client secret is stored at:

- **Linux**: `pass show webex/<instance>/oauth-client-secret`
- **macOS**: Keychain service `webex-<instance>-oauth-client-secret`

The omitted instance is `default`, so the default paths are `webex/default/oauth-client-secret` and `webex-default-oauth-client-secret`.

See `references/config.md` for full credential resolution order.
