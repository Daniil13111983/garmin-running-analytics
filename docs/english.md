# Garmin AI Coach · Connecting ChatGPT to a personal training archive

[Русский](../README.md) · [Screenshots](gallery.md) · [MCP guide](mcp.md)

**Why did my last run feel harder than usual?** Answering that question meant collecting comparable runs, sleep records and recent workload by hand. I built a local integration so ChatGPT can request the relevant records through MCP. A separate dashboard lets me check the numbers and the size of the comparison group.

## My role

I chose the workflow, defined tool boundaries and acceptance criteria, and took the application through deployment on my own PC. I used ChatGPT and Codex to implement modules iteratively, checked the results against my watch data and added backup and rollback procedures. The local system syncs Garmin Connect every three hours, stores records in SQLite and exposes selected data through read tools.

## A feature I decided to leave out

I compared four ways of predicting perceived exertion across 50 historical predictions. The model had a mean absolute error of 1.808 RPE points. A recent-history baseline scored 1.682, the historical average 1.768 and similar runs 1.898. Lower is better. I kept observed comparisons in the dashboard and left out the forecast. This evaluated exertion prediction, not ChatGPT responses.

## Product decision backed by real data

My local audit decoded **135 of 135 running FIT files**, covering **1,576.6 km** and **117,500 sensor records**. Of 6,485 stable one-minute windows, 97 lacked a usable grade estimate.

| Absolute grade limit | Eligible minutes | Distinct runs |
|---|---:|---:|
| 1% | 2,583 | 133 |
| 1.5% | 3,570 | 133 |
| 2% | 4,237 | 133 |

Relaxing the grade limit from 1% to 2% added 1,654 minutes but no new runs. I kept 1% as the default to limit terrain variation. Users can inspect the trade-off in the dashboard.

I defined the comparison rules and acceptance checks, worked iteratively with ChatGPT and Codex, and checked outputs against the original records. I separated language interpretation from numeric aggregation. One example is the minimum sample rule. When either period has fewer than five runs, the comparison tool returns a null delta so a missing estimate cannot be mistaken for zero change.

## Run the public edition

From the repository root in an active Python 3.13 virtual environment, run

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python demo_client.py
python -m streamlit run app.py
```

Open http://localhost:8501. The default report and `get_run_summary` compare two groups of seven runs. Distance rose 7.8% while total heart-rate load barely changed and average perceived effort fell from 3.86 to 3.14 out of 10. The optional `python demo_client.py --audit` command and `get_fit_audit` use [published totals from the real audit](../archive_audit.py). This is a fixed snapshot. The private database, original recordings, credentials and Garmin sync service are excluded.

**Try your own data.** Run `python -m streamlit run app.py --server.address 127.0.0.1 -- --fit-dir "/path/to/runs"` or start the stdio server with `python mcp_demo.py --fit-dir "/path/to/runs"`. Use uncompressed single-session running exports. The public parser uses UTC dates and FIT speed. The local 3.1.0 application uses local activity dates and cross-checks speed against distance. Results may differ. External AI clients may share aggregate results with their provider.

**Try the controlled example.** The second UI mode and `python demo_client.py --demo` use 72 synthetic runs with an injected trend. This separate mode exercises normal and insufficient-sample responses. It provides no evidence about the athlete's performance.

Tests cover time windows, filtering, per-run weighting, generated binary FIT fixtures and real stdio exchanges. A language model is only required for natural-language interaction. Model accuracy has not been evaluated.
