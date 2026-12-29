# Local models

Model weights are not committed. The experiments used:

- Reader/planner/judge: Qwen3-4B-Instruct-2507 Q4_K_M GGUF
  (unsloth/Qwen3-4B-Instruct-2507-GGUF), served by llama.cpp.
- Dense encoder: bge-micro-v2 ONNX int8
  (TaylorAI/bge-micro-v2, `onnx/model_quantized.onnx` + `vocab.txt`).

The lightweight local encoder is what makes zero-LLM-token memory construction possible.
The reader is only used at query time; the write path never calls it.

For a CPU/Windows environment, `llama-server` can be started as:

```bash
llama-server -m Qwen3-4B-Instruct-2507-Q4_K_M.gguf \
  --host 127.0.0.1 --port 8082 --ctx-size 8192 --parallel 2 -ngl 99
```

The experiments used a 16 GB RAM / 8 GB VRAM machine. A smaller reader will change the
absolute QA number; the memory-side evidence-recall results are reader-independent.
