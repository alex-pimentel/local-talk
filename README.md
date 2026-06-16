# Local Talk

![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind-3-06B6D4?logo=tailwindcss&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-local-000000?logo=ollama&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

**Chat离线 com IA, 100% local, com resposta em voz.**

> ⚠️ **Versão Beta** — Atualmente apenas com saída em áudio (text-to-speech). Reconhecimento de voz (speech-to-text) está nos planos.

O Local Talk é uma aplicação full-stack Dockerizada que permite conversar com modelos de linguagem (LLMs) rodando inteiramente na sua máquina — sem depender de APIs externas. Cada resposta do assistente é automaticamente convertida em áudio via TTS offline, proporcionando uma experiência conversacional completa e privada.

---

## Stack

| Camada | Tecnologia | Função |
|---|---|---|
| **Frontend** | React 18 + TypeScript + Vite + Tailwind CSS | Interface de chat responsiva com streaming em tempo real via SSE |
| **Backend** | Python 3.12 + FastAPI + Uvicorn | API REST com streaming, integração Ollama e geração de áudio |
| **LLM** | Ollama (local) | Inferência de modelos de linguagem (padrão: Qwen 3.5 0.8B) |
| **TTS** | Pocket TTS (Kyutai) | Síntese de voz 100% local, CPU-only, offline |
| **Observabilidade** | Langfuse + PostgreSQL | Tracing opcional de chamadas LLM e TTS (opcional) |
| **Infra** | Docker Compose | Orquestração de todos os serviços |

---

## Funcionalidades

- **Chat streaming** — Respostas do LLM são exibidas em tempo real via SSE
- **Seleção de modelo** — Escolha entre qualquer modelo disponível no Ollama
- **Voz integrada** — TTS automático ao final de cada resposta; 8 vozes embutidas
- **Benchmark** — Script para medir tokens/s, latência e performance dos modelos
- **100% offline** — Nenhum dado sai da sua máquina (exceto Langfuse, que é opcional)
- **Interface escura** — UI moderna em dark mode com Tailwind

![Screenshot da interface do Local Talk](dev-docs/img/Screenshot_beta.jpg)

---

## Benchmark

A pasta `benchmarks/` contém um script autônomo para avaliação de performance dos modelos:

```
benchmarks/
├── benchmark.py          # Script de benchmark (httpx)
├── Dockerfile            # Container para execução isolada
├── requirements.txt      # Dependências (httpx)
├── test_sets/
│   └── questions.json    # 10 perguntas em português
└── results/              # Resultados salvos em JSON (gitignorado)
```

**O que ele mede:**
- Tokens por segundo (tokens/s)
- Duração total por pergunta
- Latência média do modelo
- Sumário consolidado dos resultados

**Como executar:**

```bash
make benchmark
# ou diretamente:
docker compose exec backend python3 benchmarks/benchmark.py
```

Os resultados são salvos em `benchmarks/results/benchmark_YYYYMMDD_HHMMSS.json` com:
- Modelo utilizado
- Timestamp da execução
- Métricas individuais por pergunta
- Sumário (média de tokens/s, duração média, total de tokens)

---

## Arquitetura

```
                     ┌──────────────────┐
                     │    Frontend      │
                     │  React + Vite    │
                     │     :5173        │
                     └──────┬───────────┘
                            │ HTTP / SSE
                     ┌──────▼───────────┐
                     │    Backend       │
                     │   FastAPI        │
                     │     :8000        │
                     └──┬────┬──────────┘
                        │    │
               ┌────────▼┐ ┌─▼──────────┐
               │ Ollama  │ │ Pocket TTS  │
               │ :11434  │ │ (CPU-only)  │
               └─────────┘ └────────────┘
```

---

## Como executar

```bash
git clone https://github.com/seu-usuario/local-talk.git
cd local-talk

cp .env.example .env

docker compose up -d

# Frontend: http://localhost:5173
# Langfuse: http://localhost:4000 (opcional)

make test
make benchmark
```

---

## Próximos passos

Consulte `dev-docs/REVIEW.md` para uma análise detalhada do projeto e sugestões de melhoria para a próxima versão.
