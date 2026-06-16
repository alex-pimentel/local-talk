"""
Benchmark de performance do Local Talk.

Uso:
    python benchmark.py [--host http://backend:8000] [--model qwen3.5:4b]
"""

import json
import os
import sys
import time
from pathlib import Path

import httpx

HOST = sys.argv[2] if len(sys.argv) > 2 else os.getenv("API_HOST", "http://backend:8000")
MODEL = sys.argv[4] if len(sys.argv) > 4 else os.getenv("MODEL", "qwen3.5:4b")
QUESTIONS_FILE = Path(__file__).parent / "test_sets" / "questions.json"
RESULTS_DIR = Path(__file__).parent / "results"


def load_questions():
    with open(QUESTIONS_FILE) as f:
        return json.load(f)


def run_benchmark():
    questions = load_questions()
    RESULTS_DIR.mkdir(exist_ok=True)

    results = []
    client = httpx.Client(base_url=HOST, timeout=300)

    print(f"\n{'=' * 60}")
    print("  Local Talk Benchmark")
    print(f"  Host: {HOST}")
    print(f"  Model: {MODEL}")
    print(f"  Questions: {len(questions)}")
    print(f"{'=' * 60}\n")

    for i, q in enumerate(questions, 1):
        print(f"  [{i}/{len(questions)}] {q[:60]}...")
        t0 = time.perf_counter()

        try:
            resp = client.post(
                "/api/benchmark",
                json={
                    "questions": [q],
                    "model": MODEL,
                    "voice": "",
                },
            )
            data = resp.json()
            dt = time.perf_counter() - t0

            if data.get("results"):
                r = data["results"][0]
                r["benchmark_duration_s"] = round(dt, 2)
                results.append(r)
                print(f"    ✓ {r['tokens']} tokens em {dt:.1f}s ({r['tokens_per_second']} tok/s)")
            else:
                print("    ✗ sem resultados")
        except Exception as e:
            print(f"    ✗ erro: {e}")

    # Summary
    if results:
        avg_tps = sum(r["tokens_per_second"] for r in results) / len(results)
        avg_dur = sum(r["duration_s"] for r in results) / len(results)
        total_tokens = sum(r["tokens"] for r in results)

        print(f"\n{'=' * 60}")
        print("  Resumo")
        print(f"  Total perguntas: {len(results)}")
        print(f"  Total tokens: {total_tokens}")
        print(f"  Tempo medio: {avg_dur:.2f}s")
        print(f"  Tokens/s medio: {avg_tps:.2f}")
        print(f"{'=' * 60}\n")

        # Save
        ts = time.strftime("%Y%m%d_%H%M%S")
        out = RESULTS_DIR / f"benchmark_{ts}.json"
        with open(out, "w") as f:
            json.dump(
                {
                    "model": MODEL,
                    "host": HOST,
                    "timestamp": ts,
                    "results": results,
                    "summary": {
                        "avg_tokens_per_second": round(avg_tps, 2),
                        "avg_duration_s": round(avg_dur, 2),
                        "total_tokens": total_tokens,
                    },
                },
                f,
                indent=2,
            )
        print(f"  Resultados salvos em: {out}")
    else:
        print("\n  Nenhum resultado obtido.")

    return results


if __name__ == "__main__":
    run_benchmark()
