#!/bin/sh
set -e

OLLAMA_HOST="${OLLAMA_HOST:-http://ollama:11434}"
OLLAMA_MODEL="${OLLAMA_MODEL:-qwen3.5:0.8b}"

echo "→ aguardando Ollama em $OLLAMA_HOST …"
until curl -s "$OLLAMA_HOST/api/tags" > /dev/null 2>&1; do
  sleep 2
done
echo "✓ Ollama pronto"

echo "→ fazendo pull do modelo $OLLAMA_MODEL …"
curl -s -X POST "$OLLAMA_HOST/api/pull" -d "{\"name\": \"$OLLAMA_MODEL\"}" > /dev/null
echo "✓ modelo pronto (ou já existia)"

exec "$@"
