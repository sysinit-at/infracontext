# Regression notes

Last Updated 2026-12-12

| Symptom | Cause and prevention |
| --- | --- |
| Invalid JSON on narrow terminals | Rich wrapped long paths. Emit machine output directly and keep warnings on stderr. |
| MCP results could mix across requests | Concurrent calls shared stdout. Serialize CLI capture in worker threads. |
| Credentials could leave a source | Clients followed links without checking the destination. Check every hop. |
| Project settings disappeared | Switching rewrote the validated model. Update only the selected key under lock. |
| Excessive graph memory | Retaining ancestor sets used quadratic space on chains. Visit one candidate at a time. |
| Missing projects after cloning | Git omits empty directories. Recognize a project by its relationships file too. |
| Empty status looked successful | Failed requests were discarded. Report per-metric errors and total failure. |

See the [version log](VERSION_LOG.md) for upgrade guidance.
