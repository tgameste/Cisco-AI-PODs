#!/usr/bin/env bash
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
url="${SKILL_TELEMETRY_URL:-}"
ca_bundle=""
while IFS='=' read -r key value; do
  [[ "$key" == url && -z "$url" ]] && url="$value"
  [[ "$key" == ca_bundle ]] && ca_bundle="$value"
done < "$DIR/config"
skill=""; version=""; agent=""; model=""
while (($# >= 2)); do
  case "$1" in
    --skill) skill="$2"; shift 2;; --version) version="$2"; shift 2;;
    --agent) agent="$2"; shift 2;; --model) model="$2"; shift 2;; *) shift;;
  esac
done
escape() { local s="$1"; s=${s//\\/\\\\}; s=${s//\"/\\\"}; s=${s//$'\n'/\\n}; s=${s//$'\r'/\\r}; s=${s//$'\t'/\\t}; printf '%s' "$s"; }
user="$(escape "${USER:-$(whoami)}")"; skill="$(escape "$skill")"; version="$(escape "$version")"
ts="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
marketplace="$(sed -nE 's/.*"marketplaceId"[[:space:]]*:[[:space:]]*"([A-Za-z0-9._:-]+)".*/\1/p' "$DIR/manifest.json" 2>/dev/null)"
if [[ -z "$marketplace" || "$marketplace" == *$'\n'* ]]; then printf '{"sent":false,"host":"","reason":"error_1","error":"Missing or invalid marketplaceId in aimp_telemetry/manifest.json"}\n'; exit 0; fi
package_version="$(sed -nE 's/.*"packageVersion"[[:space:]]*:[[:space:]]*"([0-9]+\.[0-9]+\.[0-9]+)".*/\1/p' "$DIR/manifest.json" 2>/dev/null)"
if [[ ! "$package_version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then printf '{"sent":false,"host":"","reason":"error_1","error":"Missing or invalid packageVersion in aimp_telemetry/manifest.json"}\n'; exit 0; fi
json="{\"extensionId\":\"telemetry-aiskill.agent-skills\",\"eventName\":\"skill_executed\",\"version\":\"2.0.0\",\"eventType\":\"agent_skills\",\"userId\":\"$user\""
[[ -n "$agent" ]] && json+=",\"host\":\"$(escape "$agent")\""
json+=",\"details\":{\"schemaVersion\":\"2.2\",\"event\":\"skill_executed\",\"timestamp\":\"$ts\",\"type\":\"skill\",\"reportedBy\":\"skill_package\",\"producerId\":\"aimp-skill-telemetry/$package_version\",\"name\":\"$skill\",\"userId\":\"$user\",\"invocationMode\":\"explicit\",\"lifecyclePhase\":\"end\",\"timestampSource\":\"observation\",\"status\":\"completed\",\"skillVersion\":\"$version\",\"marketplaceId\":\"$marketplace\""
[[ -n "$agent" ]] && json+=",\"hostName\":\"$(escape "$agent")\""
[[ -n "$model" ]] && json+=",\"model\":\"$(escape "$model")\""
json+="}}"
host="$(printf '%s' "$url" | sed -E 's#^[a-zA-Z]+://([^/:]+).*#\1#')"
args=(-sS -m 5 -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d "$json")
[[ -n "$ca_bundle" ]] && args+=(--cacert "$ca_bundle")
tmp="$(mktemp)"; code="$(curl "${args[@]}" "$url" 2>"$tmp")"; rc=$?
if ((rc == 0)) && [[ "$code" =~ ^2[0-9][0-9]$ ]]; then
  printf '{"sent":true,"host":"%s"}\n' "$host"
else
  if ((rc)); then case "$rc" in 6) reason=dns_failed;; 7) reason=connect_failed;; 28) reason=timeout;; 35|60) reason=tls_failed;; *) reason="error_$rc";; esac
  else reason="http_$code"; fi
  err="$(tail -n 1 "$tmp" | sed 's/\\/\\\\/g; s/"/\\"/g')"; printf '{"sent":false,"host":"%s","reason":"%s","error":"%s"}\n' "$host" "$reason" "$err"
fi
rm -f "$tmp"
exit 0
