# Resume Screening Demo

**[Open the live demo](https://resume-screening-demo.streamlit.app)**

A Streamlit page that shows a saved report and lets visitors run the workflow live with fictional samples.

```mermaid
flowchart LR
    A[Visitor picks samples] --> B[Streamlit page]
    B -- "Sample names and token" --> C[Demo workflow in n8n]
    C --> D[Claude]
    D --> C
    C -- "Report" --> B
```

## Safeguards

| Risk | Safeguard |
|---|---|
| Visitors submit personal data | They can only choose fictional samples. The app sends sample names, and n8n refuses anything else |
| Someone calls the workflow directly | The webhook requires a token |
| Runaway cost | Five runs a day, a separate Claude key, and a monthly spend limit |
| n8n or Claude is unavailable | The saved report stays on the page |
| Error messages reveal account details | Visitors see a general message, and the details stay in the n8n log |

The five-run limit is approximate if several people start a run at the same moment.

## Difference from the main workflow

The demo uses the same prompts and scoring as [Resume Screening](../README.md), but it starts from the samples' text. It skips reading the PDF and Word files, and it doesn't send email alerts.

## Run it yourself

1. In n8n, create a data table named `demo_run_log` with these columns:

   | Column | Type |
   |---|---|
   | `run_id`, `run_date`, `started_at`, `status`, `job_id`, `failed_step`, `error_message` | String |
   | `candidates`, `seconds` | Number |

2. Import [`resume-screening-demo.json`](../workflow/resume-screening-demo.json) and select that table in **Get Runs Today**, **Log Run Started**, and **Log Run Finished**.
3. Add your Anthropic credential to both model steps.
4. In **Demo Request**, add a Header Auth credential named `X-Demo-Token` with a long random value. Then publish the workflow.
5. Copy `secrets.example.toml` to `.streamlit/secrets.toml` and fill in both values.
6. Start the app:

   ```bash
   cd resume-screening/demo
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   streamlit run streamlit_app.py
   ```

Without the secrets, the page still works and shows only the saved report.
