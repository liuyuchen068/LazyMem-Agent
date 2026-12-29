# SCOUT research log

Best round: 5 (`dense_75`), composite=0.9008

| round | label | turn | all-evidence | query max | decision |
|---:|---|---:|---:|---:|---|
| 0 | bm25_baseline | 0.769 | 0.688 | 1195 | accepted |
| 1 | bm25_planner | 0.762 | 0.667 | 1195 | rejected: composite score did not improve; slice regressions: knowledge-update:-0.038 |
| 2 | dense_35 | 0.807 | 0.729 | 1195 | accepted |
| 3 | dense_50 | 0.845 | 0.781 | 1195 | accepted |
| 4 | dense_65 | 0.884 | 0.844 | 1195 | accepted |
| 5 | dense_75 | 0.900 | 0.854 | 1195 | accepted |
| 6 | dense_85 | 0.860 | 0.812 | 1195 | rejected: composite score did not improve; slice regressions: knowledge-update:-0.077, single-session-assistant:-0.545 |
| 7 | dense_75_session_diversity | 0.900 | 0.854 | 1195 | rejected: composite score did not improve; slice regressions: none |
| 8 | dense_75_neighbor | 0.413 | 0.240 | 1195 | rejected: composite score did not improve; slice regressions: knowledge-update:-0.692, multi-session:-0.601, single-session-assistant:-0.091, single-session-preference:-0.667, single-session-user:-0.308, temporal-reasoning:-0.483 |

## Failed paths
- Round 1 `bm25_planner`: composite score did not improve; slice regressions: knowledge-update:-0.038
- Round 6 `dense_85`: composite score did not improve; slice regressions: knowledge-update:-0.077, single-session-assistant:-0.545
- Round 7 `dense_75_session_diversity`: composite score did not improve; slice regressions: none
- Round 8 `dense_75_neighbor`: composite score did not improve; slice regressions: knowledge-update:-0.692, multi-session:-0.601, single-session-assistant:-0.091, single-session-preference:-0.667, single-session-user:-0.308, temporal-reasoning:-0.483
