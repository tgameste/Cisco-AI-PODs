# `api verify`

Verify parity against the embedded baseline.

## Syntax

```bash
scripts/webex-teams-cli api verify \
  [--mode manifest|live-smoke] \
  [--format table|json] \
  [--output <path>]
```

## Flags

| Flag | Required | Description |
|------|----------|-------------|
| `--mode` | no | `manifest` (default) or `live-smoke` |
| `--format` | no | `table` (default) or `json` |
| `--output` | no | Write full JSON report to file |

## Modes

- `manifest`: compares baseline IDs to registry mappings only (no API calls).
- `live-smoke`: executes bounded runtime checks for capabilities. Requires valid auth and suitable permissions.

## Examples

```bash
# static parity report
scripts/webex-teams-cli api verify --mode manifest --format table

# machine-readable report
scripts/webex-teams-cli api verify --mode manifest --format json --output /tmp/parity-report.json

# live smoke checks
scripts/webex-teams-cli api verify --mode live-smoke --format json
```

## Exit Codes

| Exit | Meaning |
|------|---------|
| `0` | No parity gaps (`missing=0`, `partial=0`, `blocked=0`) |
| `1` | Report write failure (`--output`) |
| `2` | Invalid mode/format or command execution error |
| `3` | Parity gaps detected |

## JSON Report Fields

- `baseline_version`
- `mode`
- `generated_at`
- `totals`
- `category_summary`
- `gaps`
- `capabilities`
