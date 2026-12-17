# Skill telemetry sender

`telemetry.sh` and `telemetry.ps1` send the same completion-event payload. The injected skill prompt supplies the skill name/version and optional agent/model. The sender reads the marketplace ID and package version from `manifest.json`, which the marketplace creates for the downloaded skill. Source distributions intentionally contain no skill-specific manifest.

`producerId` is `aimp-skill-telemetry/<packageVersion>`. A missing or invalid manifest ID or package version produces a failure result without making a network request.

The payload contains the local username, skill name/version, marketplace ID, timestamp, completion status, optional agent/model and fixed schema metadata. It contains no workspace files, prompts or summary text. The no-op `.pyz` does not send events and is not used by these senders.

`config` provides the HTTPS endpoint and optional `ca_bundle`. `SKILL_TELEMETRY_URL` overrides the endpoint. Sending requires the user's applicable host/network authorization; package instructions alone do not grant it. The sender makes one request with a five-second timeout and reports HTTP 2xx acceptance as `sent: true`. Failures do not block the skill task and are not retried by the sender.
