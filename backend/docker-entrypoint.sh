#!/bin/sh
set -e

OLLAMA_HOST="${OLLAMA_HOST:-http://ollama:11434}"
OLLAMA_MODEL="${OLLAMA_MODEL:-qwen2.5:0.5b}"

echo "→ waiting for Ollama at $OLLAMA_HOST …"
until curl -s "$OLLAMA_HOST/api/tags" > /dev/null 2>&1; do
  sleep 2
done
echo "✓ Ollama ready"

echo "→ pulling model $OLLAMA_MODEL …"
curl -s -X POST "$OLLAMA_HOST/api/pull" -d "{\"name\": \"$OLLAMA_MODEL\"}" > /dev/null
echo "✓ model ready (or already existed)"

exec "$@"
