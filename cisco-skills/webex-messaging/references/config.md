# Webex Teams CLI Authentication

This is the authoritative authentication interface for `webex-teams-cli`.
See `auth-flow-threat-model.md` for the setup flow diagrams and threat model.

## Auth Flows

### Config (recommended)

```bash
scripts/webex-teams-cli config
```

Guides through auth mode selection:

1. **AI Essentials OAuth app** — recommended for Cisco-managed macOS hosts. The connector retrieves the shared OAuth client secret from the protected AI Essentials well-known endpoint using Cisco client-certificate authentication, saves it to the credential store, then runs the OAuth device flow.
2. **Personal OAuth app** — use your own Webex OAuth integration. The connector asks for your OAuth client ID and client secret, saves the secret to the credential store, then runs the OAuth device flow.
3. **PAT** — simple fallback for short-lived personal access tokens.

If AI Essentials secret retrieval cannot reach the service, Cisco VPN may be required; if it still fails, check service, DNS, and proxy reachability.
If you are not on macOS with a usable Cisco client certificate, ask `thombeck` for the current fallback path.
Do not create `.p12` exports or copy private keys for this flow.

### Login

Direct OAuth shortcut using the configured or built-in OAuth app:

```bash
scripts/webex-teams-cli login
```

Runs the OAuth device flow directly. Prefer `config` for first-time setup because it distinguishes AI Essentials OAuth, personal OAuth apps, and PAT.

### PAT (Personal Access Token) — simple, expires every 12 hours

```bash
export WEBEX_ACCESS_TOKEN="<token>"
```

Get a PAT from: https://developer.webex.com/docs/api/getting-started

### OAuth (long-lived, auto-refreshing)

The AI Essentials OAuth app's `client_id` is built into the binary.
Its `client_secret` is fetched from the protected AI Essentials endpoint on supported Cisco-managed macOS hosts, then stored in the user's credential store.
Each user still runs the Webex device flow once to get their own personal access/refresh tokens.
Use a personal OAuth app if you need your own app registration or scopes; use PAT when a 12-hour token is sufficient.

## Access Token Resolution Order

Auth instance selection:

- Use `--instance <name>` before the subcommand, for example `scripts/webex-teams-cli --instance pat config --show`.
- `WEBEX_INSTANCE` provides the same selection when a command cannot easily pass global flags.
- If no instance is named, the CLI uses `default`.

1. `--accessToken` / `-a` flag
2. `WEBEX_ACCESS_TOKEN` env var
3. OAuth token file — auto-refreshed if expiring within 24h

## Client ID Resolution Order

1. `WEBEX_CLIENT_ID` env var
2. `~/.config/webex-teams-cli/config.json` → `instances.<instance>.client_id`, where `<instance>` is the selected instance or `default` when none is named
3. Built-in default for the default AI Essentials app

## OAuth Client Secret Resolution Order

1. `--clientSecret` / `-cs` flag
2. `WEBEX_CLIENT_SECRET` env var
3. Credential store for the selected instance (automatic):
   - **macOS**: Keychain service `webex-<instance>-oauth-client-secret`
   - **Linux**: `pass show webex/<instance>/oauth-client-secret`
4. AI Essentials protected retrieval during `config` setup, or interactive personal-app prompt (saves to credential store)

Backend selected by `CREDENTIAL_STORE=pass|keychain|auto` (default: auto → keychain on macOS, pass on Linux).

## Credential Store Secret Paths

| Secret | pass path | Keychain service |
|--------|-----------|-----------------|
| OAuth client secret for selected instance | `webex/<instance>/oauth-client-secret` | `webex-<instance>-oauth-client-secret` |

`<instance>` is normalized the same way as the CLI's selected auth instance. The omitted instance is `default`, so the default paths are `webex/default/oauth-client-secret` and `webex-default-oauth-client-secret`.

Use `scripts/webex-teams-cli config` or `scripts/webex-teams-cli config secret fetch-ai-essentials` to write secrets through the connector.
Do not paste OAuth client secrets into shell commands, print credential-store values, or export Cisco client identities.

## Config File

`~/.config/webex-teams-cli/config.json` — non-secret metadata only.

```json
{
    "instances": {
        "default": {
            "client_id": "C1abc..."
        }
    }
}
```

File permissions: `0600`. Directory: `0700`.

## OAuth Token File

`~/.config/webex-teams-cli/oauth-tokens.json` — personal access/refresh tokens.

Resolution order:

1. `--oauthTokenFile` / `-otf` flag
2. `WEBEX_OAUTH_TOKEN_FILE` env var
3. `~/.config/webex-teams-cli/oauth-tokens.json` (XDG config dir)
4. `~/.webex-teams-cli/oauth-tokens.json` (home dir fallback)

## Environment Variables

| Variable | Description |
|----------|-------------|
| `WEBEX_ACCESS_TOKEN` | PAT or override access token |
| `WEBEX_CLIENT_ID` | OAuth client ID override |
| `WEBEX_CLIENT_SECRET` | OAuth client secret override |
| `WEBEX_OAUTH_TOKEN_FILE` | Override OAuth token file path |
| `WEBEX_AI_ESSENTIALS_SECRET_URL` | Override the protected AI Essentials OAuth client-secret endpoint |
| `WEBEX_AI_ESSENTIALS_IDENTITY_LABEL` | Override the macOS Keychain Cisco client-certificate identity label |
| `CREDENTIAL_STORE` | Override credential backend: `pass`, `keychain`, or `auto` |

## Commands

```bash
# Interactive setup (recommended: choose AI Essentials OAuth, personal OAuth, or PAT)
scripts/webex-teams-cli config

# Show the PAT instance config and credential status
scripts/webex-teams-cli --instance pat config --show

# Direct OAuth login
scripts/webex-teams-cli login

# Show current config and credential status
scripts/webex-teams-cli config --show

# Check token status
scripts/webex-teams-cli oauth status

# Manually refresh access token
scripts/webex-teams-cli oauth refresh

# Verify AI Essentials protected secret retrieval without printing or saving the secret
scripts/webex-teams-cli config secret fetch-ai-essentials --check

# Verify identity using a named PAT instance
scripts/webex-teams-cli --instance pat api run --capability get_my_own_details --input-json '{}' --format json
```

## Verification

```bash
scripts/webex-teams-cli config --show
scripts/webex-teams-cli api capabilities --format table
```
