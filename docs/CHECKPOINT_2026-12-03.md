# Operations AI checkpoint — December 3, 2026

This is the current shared baseline for the three developers. The original [team execution plan](TEAM_EXECUTION_PLAN.md) describes the intended sprints; its earlier “Current baseline” and gap list are historical. Use this checkpoint for present status.

## Completed and on main

- CSV upload, numeric duration selection, validation/exclusion counts, deterministic statistics, candidate distribution fits, chart data, and an offline end-to-end run. The included call-center CSV supports a repeatable demonstration.
- Three bounded OpenAI stages with separate Analyst, Interpreter, and Output/Grounding responsibilities. Versioned stage reports and `FinalReportV1` define the handoffs; deterministic lineage checks guard upstream references. Offline mode returns the same contract shapes.
- The Streamlit workspace presents executive conclusions, distribution fit, data quality, agent review, and technical details as readable cards. Full-size charts and category content open in an overlay. Hover requires one second; leaving dismisses immediately. The compact right dock provides optional, read-only local report chat through Docker Model Runner.
- Personal keys stay in ignored `.env` files. Product calls have a three-call ceiling, disabled SDK retries, bounded input/output, and timeouts. Automated tests use offline or fake clients. README, contract documents, screenshots, development log, and AI log are present.
- Latest integrated commit at this checkpoint: `edeee6a` on `main`, also pushed to `origin/main`. The last integration passed 23 tests, Ruff, and the offline browser walkthrough. This verifies the sample workflow, not the full project completion criteria.

## Still to complete

1. **Shared evaluation set:** save representative ready, limited/ambiguous, needs-information, and blocked cases. Include clean, invalid, constant/sparse, skewed, and outlier-heavy inputs. State expected status, supported claims, prohibited claims, and graph behavior for each. Run them offline in CI/local tests without API credits.
2. **Grounding enforcement:** resolve final-report evidence field paths against actual typed evidence, reject unsupported references, and quarantine blocked report content before it reaches the user-facing summary. Verify upstream Analyst and Interpreter mistakes cannot be silently repaired or repeated by the Output Agent.
3. **Model and prompt comparison:** version prompts and run the same saved cases against at least two deliberately selected model configurations. Record quality/grounding results, latency, token counts, and estimated cost, then document why one configuration was chosen. Paid runs must be manually initiated and remain within existing limits.
4. **Integration and demo:** test the complete path with invalid and ambiguous datasets, confirm units/exclusions with a human, rehearse from a fresh clone and personal `.env`, record contribution/review evidence and known limitations, and prepare the final report/demo. Persisted follow-up confirmations and a deployment/API boundary are later decisions, not prerequisites for the core demonstration.

## Next assignments

| Owner | Next deliverable | Review partner |
| --- | --- | --- |
| Data Analyst owner | Deterministic evidence fixtures covering edge cases, fit warnings, and valid chart inputs; add an external test case for the Output stage. | Interpreter owner |
| Interpreter owner | Evaluation cases for unsupported bottleneck, staffing, capacity, and causal claims; version the prompt and prepare the two-model comparison rubric. | Output owner |
| Charles — Output and Grounding | Saved ready/needs-information/blocked final-report examples and deterministic evidence-path resolution; block unsupported content before display. | Data Analyst owner |

The first shared integration point is the fixture format and scorecard. Agree on those before parallel prompt or schema changes. Every stage needs a review and a test contribution from another developer; update both logs for material work. The [architecture](ARCHITECTURE.md), [stage contracts](STAGE_REPORT_CONTRACTS.md), and [final report contract](FINAL_REPORT_CONTRACT.md) remain the source for interfaces.
