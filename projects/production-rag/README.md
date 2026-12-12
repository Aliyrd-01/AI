---
title: Production RAG
emoji: 🔎
colorFrom: indigo
colorTo: red
sdk: docker
app_port: 7860
pinned: false
short_description: Hybrid retrieval (dense + sparse RRF), citations, 11 strategies
---

# Production RAG — Hybrid Retrieval + Citations

A RAG pipeline with **measurable** quality: hybrid search (dense + sparse, RRF),
reranking, citations and an honest refusal. The vector index lives in Qdrant Cloud and the
app stays thin (Streamlit + FastEmbed); it runs locally, in Docker or behind a public tunnel.

## Quick start

```powershell
# 1) locally
pip install -r requirements.txt
Copy-Item .env.example .env      # fill in the Qdrant/LLM keys
streamlit run app.py

# 2) public link (free, no account)
tools\start-rag-public.cmd   # prints a trycloudflare.com URL

# 3) Docker
docker build -t production-rag .
docker run -p 7860:7860 --env-file .env production-rag
```

## Architecture

```mermaid
flowchart LR
  Q[Question] --> D[Dense: nomic-embed v1.5]
  Q --> S[Sparse: BM25 + client IDF]
  D --> F[RRF fusion]
  S --> F
  F --> R{Rerank / expand}
  R -->|CrossEncoder| C[Context assembly]
  R -->|LLM rerank| C
  R -->|HyDE / multi-query| C
  C --> L[LLM pool: Qubax → Zen → Mistral → OpenRouter]
  L --> A[Answer with citations]
  A --> G[Grounding check + abstention]
```

## Layers

| Layer | Implementation |
|---|---|
| Vector store | Qdrant Cloud, `rag_v2_q_test` — 310,746 MS MARCO chunks |
| Dense | `nomic-ai/nomic-embed-text-v1.5` (768d, COSINE, INT8) via FastEmbed |
| Sparse | `Qdrant/bm25` + client-side BM25 IDF (`eval/idf_stats.json`) |
| Fusion | Reciprocal Rank Fusion (server-side) or weighted RRF |
| Rerank | `Xenova/ms-marco-MiniLM-L-6-v2` (ONNX, no PyTorch) or LLM rerank |
| Generation | LLM pool (Qubax → Zen → Mistral → OpenRouter) with a citation prompt `[n](msmarco#id)` |
| Guardrails | context sanitising (prompt injection) + `<<<CONTEXT>>>` delimiters |
| UI | Streamlit (streaming, trace, A/B, cost, feedback) |
| Observability | LangSmith (EU) — optional: `LANGCHAIN_TRACING_V2=true`, endpoint `https://eu.api.smith.langchain.com` |

## Retrieval strategies (11)

`hybrid` (default) · `hybrid_diverse` (MMR) · `hybrid_cross_encoder` · `hybrid_hyde` ·
`hybrid_hyde_cross_encoder` · `multi_query` (LLM rewrites) · `dense_only` · `sparse_only` ·
`hybrid_weighted` · `hybrid_llm_rerank` · `dense_hyde`.

## Retrieval metrics (100 MS MARCO questions, qrels train.tsv)

| Strategy | Hit@5 | Hit@10 | MRR@10 | NDCG@10 | avg s |
|---|---|---|---|---|---|
| **hybrid + CrossEncoder** | **0.86** | **0.94** | **0.66** | **0.729** | 3.7 |
| hybrid + HyDE + CrossEncoder | 0.85 | 0.93 | 0.63 | 0.703 | 3.66 |
| hybrid + HyDE | 0.81 | 0.88 | 0.53 | 0.616 | 2.7 |
| dense only (nomic v1.5) | 0.80 | 0.90 | 0.54 | 0.623 | 0.27 |
| dense + HyDE | 0.78 | 0.90 | 0.56 | 0.639 | 3.1 |
| hybrid (RRF + IDF) | 0.75 | 0.87 | 0.50 | 0.587 | 0.19 |
| hybrid + MMR diversity | 0.69 | 0.80 | 0.47 | 0.549 | 0.20 |
| multi-query (LLM rewrites) | 0.80 | 0.87 | 0.58 | 0.654 | 2.94 |
| sparse only (BM25 + IDF) | 0.54 | 0.69 | 0.36 | 0.435 | 0.16 |

Source — `eval/results_retrieval.json` (the "Retrieval benchmarks" tab in the UI).
Ground truth = the relevant `doc_id` is present in the index; documents are deduplicated by `doc_id`.

On the same 30 questions: `hybrid` NDCG@10 0.615, **`hybrid_ce` 0.728**, `multi_query` 0.606.
The gain comes from the CrossEncoder; HyDE and multi-query **do not help** on this corpus and only
add latency — the measurement showed the "fancy" strategies are not justified here.

**Generation** quality (LLM judge: faithfulness / answer relevancy / citation validity) —
`eval/eval_generation.py` → `eval/results_generation.json` (the "Generation benchmarks" tab).
A run over 30 questions: faithfulness **0.965**, answer relevancy **0.917**, citation validity **1.000**
(extendable with `--limit N`).

## Cost and latency

| Component | Cost |
|---|---|
| Embeddings / retrieval / rerank | **$0** (all local, FastEmbed) |
| Generation (Qubax qwen3-235b) | ~$0.00002–0.00003 per request |
| Hosting (local + Cloudflare tunnel) | **$0** |
| Qdrant Cloud | free tier |

## Evaluation (reproducible)

```powershell
python eval/eval_retrieval.py  --strategies hybrid,hybrid_ce,hybrid_hyde   # retrieval
python eval/eval_generation.py --strategy hybrid --limit 30                # generation
python eval/smoke_app.py                                                   # UI / regression smoke
```

## Deployment

| Host | RAM | Status |
|---|---|---|
| Docker (VPS / Oracle Always Free / local) | 2–24 GB | always on, full control |
| Google Cloud Run | up to 8 GB | free tier, scale-to-zero, needs a GCP project |
| Streamlit Community Cloud | ~2.7 GB | free; builds from `requirements.txt` (`.python-version` = 3.12) |
| Hugging Face Spaces (Docker SDK) | 16 GB | **PRO required** — since 2026 only Static Spaces are free |

The FastEmbed model cache lives in `FASTEMBED_CACHE_PATH` (default `./fastembed_cache` next to the
project) so ~600 MB is not downloaded again and not stored on the system drive.

## Limitations & next steps

- **Mojibake in the corpus** (`Colorâ€"` instead of `Color—`): fixed **on read** (`_fix_mojibake`);
  a real cure needs re-indexing (postponed, needs approval). The cause is a broken encoding during
  the MS MARCO indexing.
- **Corpus coverage**: 310,746 chunks are indexed (a subset of the 8.84M MS MARCO rows).
- **Refusal score threshold** is set by hand (RRF/CE/cosine use different scales).
- **Router** (automatic strategy choice by question type) is not implemented.
- Next: multi-query as the UI default, RAGAS as a second judge, semantic cache.

## Files

```
app.py                          Streamlit UI (streaming, trace, A/B, cost, feedback)
scripts/common.py               LLM pool + FastEmbed wrappers
scripts/module_5_retrieval.py   Qdrant hybrid search, HyDE, multi-query, rerank, mojibake fix
scripts/module_7_generation.py  citations, streaming, grounding, context sanitising
eval/eval_retrieval.py          retrieval metrics (Hit/MRR/NDCG)
eval/eval_generation.py         generation metrics (LLM judge)
eval/smoke_app.py               UI regression smoke
tools/                          local public run (start-rag-public.cmd + cloudflared)
Dockerfile                      deterministic container
```
