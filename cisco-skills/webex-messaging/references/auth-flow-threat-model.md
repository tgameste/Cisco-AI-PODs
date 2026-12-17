# Webex Authentication Flow And Threat Model

This document describes the supported Webex authentication setup paths for `webex-teams-cli` and the security model for AI Essentials OAuth client-secret retrieval.

## Supported Setup Scenarios

```mermaid
flowchart TB
  Start[User runs webex-teams-cli config] --> Choice{Auth choice}

  Choice -->|PAT| PAT[Show Webex developer portal guidance]
  PAT --> PATEnv[User sets WEBEX_ACCESS_TOKEN]
  PATEnv --> PATUse[CLI uses PAT until it expires]

  Choice -->|Personal OAuth app| Personal[Ask for user's client ID and client secret]
  Personal --> PersonalStore[Store client secret in credential store]
  PersonalStore --> DeviceFlow[Run Webex device authorization]
  DeviceFlow --> OAuthTokens[Store access and refresh tokens]

  Choice -->|AI Essentials OAuth app| MacCheck{macOS with Cisco client cert?}
  MacCheck -->|yes| MTLS[Use Keychain-backed mTLS to protected well-known endpoint]
  MTLS --> Reachable{Endpoint reachable?}
  Reachable -->|yes| Secret[Receive AI Essentials OAuth client secret]
  Secret --> SharedStore[Store client secret in credential store]
  SharedStore --> DeviceFlow
  Reachable -->|no| VPN[Tell user Cisco VPN may be required; check service, DNS, and proxy reachability]
  MacCheck -->|no| Fallback[Ask thombeck for current fallback path]
```

## AI Essentials OAuth Secret Retrieval

```mermaid
sequenceDiagram
  participant User
  participant CLI as webex-teams-cli
  participant KC as macOS Keychain
  participant GW as AI Essentials Gateway
  participant Webex as Webex OAuth

  User->>CLI: Select AI Essentials OAuth app
  CLI->>KC: Find CiscoUserNetworkAccess identity
  KC-->>CLI: Leaf certificate and non-exported signing handle
  CLI->>GW: GET /.well-known/webex-token-secret over mTLS
  GW->>GW: Verify client cert chain against Cisco network-access CA
  GW-->>CLI: AI Essentials OAuth client secret
  CLI->>CLI: Save secret in credential store
  CLI->>Webex: Start OAuth device flow
  Webex-->>CLI: User access and refresh tokens
  CLI->>CLI: Save token metadata and token secrets
```

The protected well-known endpoint returns the AI Essentials OAuth client secret, not a Webex access token.
The user still completes Webex OAuth and receives personal access and refresh tokens from Webex.

## Failure And Fallback Scenarios

| Scenario | Expected behavior | Secret exposure expectation |
|---|---|---|
| PAT selected | CLI prints PAT setup guidance only. | No AI Essentials secret retrieval runs. |
| Personal OAuth selected | CLI asks for the user's app client ID and client secret. | Secret input is hidden and stored through the credential store. |
| AI Essentials selected on macOS with Cisco cert and reachable endpoint | CLI retrieves the shared OAuth client secret through mTLS and stores it. | Secret is not printed; diagnostic mode reports only length/status. |
| AI Essentials endpoint unreachable | CLI tells the user Cisco VPN may be required and also points to service, DNS, and proxy reachability checks. | Secret is not returned or stored. |
| Unsupported platform or missing Cisco client cert | CLI tells the user to ask `thombeck` for the fallback path. | No private key export or `.p12` creation is requested. |
| Request without client cert | TLS handshake or request fails before a secret body is returned. | Response body is empty; the secret is not disclosed. |
| Spoofed `X-Client-Cert-*` headers | Gateway ignores or overwrites client-supplied identity headers. | Authorization depends on verified TLS client cert metadata only. |

## Trust Boundaries

```mermaid
flowchart LR
  subgraph UserHost[User macOS Host]
    CLI[webex-teams-cli]
    Store[Credential store]
    Keychain[Keychain private key]
  end

  subgraph Gateway[AI Essentials Gateway]
    Caddy[Caddy mTLS listener]
    SecretEnv[WEBEX_OAUTH_CLIENT_SECRET_CURRENT]
  end

  subgraph Webex[Webex Cloud]
    OAuth[OAuth endpoints]
    API[Messaging APIs]
  end

  Keychain -->|signs TLS challenge; key non-exported| CLI
  CLI -->|mTLS| Caddy
  Caddy -->|serves secret after cert verification| CLI
  CLI -->|stores secret and tokens| Store
  CLI -->|OAuth device flow| OAuth
  CLI -->|Bearer token| API
```

Trust assumptions:

- Cisco client-certificate private keys remain non-exportable and OS-backed.
- The gateway trusts public Cisco network-access CA certificates, not individual user leaf certs.
- The gateway's OAuth client-secret environment value is runtime secret material and must not be committed or logged.
- The connector stores OAuth client secrets and OAuth tokens only through the configured credential store.
- PAT remains an explicit user-provided override through `WEBEX_ACCESS_TOKEN`.

## MAESTRO-Oriented Threat Model

### L1 Foundation Model / Agent Framework

No model is in the authentication decision path.
The skill documentation can guide an agent to run setup commands, so instructions must keep secret-safe defaults: do not print tokens, do not request `.p12` exports, and do not tell the agent to reveal credential-store values.

Primary controls:

- Skill docs state "never print full tokens or secrets."
- The AI Essentials check command reports retrieval success without printing or saving the secret when `--check` is used.
- Config frontmatter keeps launcher commands simple and does not include shell pipelines that could expose secrets.

### L2 Data Operations

Sensitive data includes the AI Essentials OAuth client secret, Webex OAuth access and refresh tokens, PAT values, Cisco certificate metadata, and runtime gateway secret environment values.

Threats and controls:

- **Secret leakage through logs:** Caddy deletes credential headers from access logs; connector diagnostics do not print retrieved secret values.
- **Secret leakage through repo files:** Runtime secrets, private keys, user leaf certs, `.p12` files, and OAuth tokens are outside committed files; docs explicitly prohibit creating `.p12` exports for this flow.
- **Token confusion:** The protected endpoint returns an OAuth client secret, not a Webex access token; OAuth tokens still come from Webex after user authorization.

### L3 Agent Ecosystem

Agents using this skill may run Webex commands on behalf of the user.
The risk is an agent choosing an unsafe setup or diagnostic command.

Primary controls:

- The skill routes setup through `scripts/webex-teams-cli config`.
- The documented diagnostic path is `config secret fetch-ai-essentials --check`, which verifies retrieval without printing or saving the secret.
- Mutating Webex API operations remain confirmation-gated by the skill safety model.

### L4 Deployment And Infrastructure

The gateway exposes a dedicated mTLS listener for `/.well-known/webex-token-secret`.
Client authentication is negotiated during TLS, before HTTP routing.

Threats and controls:

- **No-cert client retrieves secret:** Caddy `require_and_verify` rejects clients without a Cisco client certificate; verified negative tests return a zero-byte body.
- **Spoofed identity headers:** Gateway policy must ignore or overwrite inbound `X-Client-Cert-*` headers and derive identity from verified TLS state.
- **Wrong listener exposure:** The protected route should live on a listener or host where client auth is mandatory; do not mix it into a path-only rule on a listener that accepts anonymous TLS.
- **Secret reuse:** `WEBEX_OAUTH_CLIENT_SECRET_CURRENT` must be distinct from analytics ingest tokens and InfluxDB tokens.

### L5 Observability And Evaluation

The system needs enough diagnostics to distinguish VPN, unsupported-platform, and missing-certificate failures without exposing secrets.

Threats and controls:

- **Overly verbose errors:** User-facing messages should give concise reachability guidance such as "Cisco VPN may be required" or "ask thombeck" without dumping secret response bodies.
- **Insufficient negative testing:** Verification must cover no-cert rejection, valid-cert success, method restrictions, and existing analytics route compatibility.
- **Secret in test output:** Tests should assert body length, status, or hash when needed; do not print the secret body.

### L6 Security And Governance

The shared AI Essentials OAuth app centralizes one app secret while preserving per-user OAuth tokens.
Compromise of the app secret could enable unauthorized OAuth flows if combined with user authorization, so the secret must be treated as sensitive runtime material.

Threats and controls:

- **Private-key export pressure:** The connector must use Keychain-backed signing and must not request `.p12` export as a workaround.
- **Unauthorized certificate chains:** Gateway trust pool must contain Cisco network-access CAs only and should be reviewed when CA material changes.
- **Fallback path abuse:** The `ask thombeck` fallback is operational debt; it should not become a documented command that prints or transmits the shared secret in chat.
- **Revocation gap:** Base chain verification may not enforce OCSP/CRL policy; full revocation handling is deferred until Cisco PKI policy is confirmed.

### L7 Supply Chain And Dependencies

The connector depends on `github.com/ebitengine/purego` for no-cgo macOS framework calls.
The skill wrapper depends on a pinned connector release tag.

Threats and controls:

- **Dependency drift:** Pin `purego` in `go.mod` and keep the Keychain bridge isolated in `internal/identitycert`.
- **Unreleased docs drift:** Do not update the skill wrapper pin until the connector release tag contains the AI Essentials auth changes.
- **Nix wrapper contention:** Keep the canonical `NIX_CACHE_HOME` block and `--option eval-cache false` in skill wrappers.

## Verification Checklist

- `webex-teams-cli config secret fetch-ai-essentials --check` succeeds against the protected endpoint on macOS with a Cisco client certificate and does not print the secret.
- A plain request without a client certificate fails and returns a zero-byte body.
- Caddy config adapts with the Cisco client-CA bundle.
- Connector tests pass with `CGO_ENABLED=0`.
- `scripts/verify-skill.py skills/webex-messaging` passes after the connector tag is updated.
- Documentation keeps PAT and personal OAuth app setup available and does not describe private-key export.
