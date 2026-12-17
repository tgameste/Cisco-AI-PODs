# API login when needed

Only `search`, `profile`, `org` and `presence` need this credential. Native `chain`, `manager`, `reports` and `photo` work independently.

1. On the user's Mac, using this same package, run:

```sh
python3 scripts/directory.py auth --ads USER@ADS_HOST
```

2. Complete the normal Cisco SSO/Duo flow. If Chrome asks to let **scripts.cisco.com access other apps and services on this device**, allow it for this initiated login so the temporary local callback can receive the service credential. Wait for confirmation of delivery. If that listener timed out, rerun `auth` rather than Retry on an old page.
3. On ADS, verify actual access with `python3 scripts/directory.py profile OWN_CEC`, then resume the original request. `doctor` checks only local API credential presence/expiry; it is not an API read test.

The helper stores the credential privately and transfers only that credential over authenticated SSH to the selected ADS. Never paste its value into chat. Each team member uses their own account and authorized ADS.

For another ADS while the credential remains valid:

```sh
python3 scripts/directory.py transfer --ads USER@ANOTHER_ADS
```

Default credential file: `~/.local/share/codex-directory/access.json`. `--credential-file PRIVATE_JSON` selects another explicitly provided private file. Keep it outside the skill. A 401/rejected or expired credential needs normal renewal; a 403 needs the product's normal entitlement/opt-in resolution. Do not silently substitute accounts or forward this credential to another service.

The API route uses `scripts.cisco.com` for profile/search/organization and `quicker-apis.cisco.com` for Webex presence/contact, as documented by Cisco's [Directory integration](https://ide.cisco.com/mcp/?server=6a2b01184d739116ce7c7cbb). It does not follow credential-bearing redirects. No browser extension is required for normal API requests after login.
