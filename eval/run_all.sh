#!/usr/bin/env bash
# Every text-only config on both question sets (RTX 3060: everything on the GPU).
set -e
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 AUX_DEVICE=${AUX_DEVICE:-cuda:0} EMBED_DEVICE=${EMBED_DEVICE:-cpu} PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for q in test100_questions eval_questions; do
  QUESTIONS=$q ./.venv/bin/python -u eval/run_local.py E_auto A_closed_book B_rag_text C_rag_text_optq F_per_option_text
done
