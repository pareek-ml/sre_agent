#!/usr/bin/env bash
set -e

# Check if MODE is provided
MODE="${1:-}"
if [[ "$MODE" != "on" && "$MODE" != "off" ]]; then
    echo "Usage: $0 [on|off]"
    exit 1
fi

URL="http://localhost:8000/incident/$MODE"

echo "Setting incident mode to: $MODE"
curl -s -X POST "$URL" | jq . || {
    echo "Failed to set incident mode to $MODE"
    exit 1
}
echo ""
