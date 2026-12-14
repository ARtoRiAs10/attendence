# Benchmarks
Backend: `python benchmarks/bench.py` (seed 42, synthetic 16-dim embeddings; 200 enrolled + 100 impostor samples). Baseline = raw-Euclidean nearest-sample (analog of the original raw-pixel KNN on pixels, forced-choice, never rejects unknowns). Production = cosine-to-centroid + threshold (`FaceMatcher`).
| Metric | Baseline | Production | Delta |
|---|---|---|---|
| Closed-set accuracy | 188/200 = 94.0% | 195/200 = 97.5% | +3.5 pp |
| Impostor rejection | 0/100 = 0% | 79/100 = 79.0% | new capability |
| Overall correct decisions | 62.7% | **91.3%** | **+28.7 pp** |
Tests: backend 21 passed (77% total incl. untested prod cv2 paths; core 97%), UI 3 passed, `tsc --noEmit` clean. Latency not claimed (synthetic CPU micro-bench would not represent camera/HTTP).
