# Resume Screening

An n8n workflow that scores resumes against a job description, cites the wording behind each requirement, and produces a ranked report for a person to review.

[![Watch the walkthrough video](https://img.youtube.com/vi/KpS3ydmBLtw/hqdefault.jpg)](https://www.youtube.com/watch?v=KpS3ydmBLtw)

**[Try the live demo](https://resume-screening-demo.streamlit.app)** with fictional samples. No sign-in or setup needed. Live runs are limited each day, and a saved report is always available.

> This is a portfolio demonstration. It supports a human reviewer and should not be used to make hiring decisions on its own.

## The problem

Reading many resumes against one job description is slow, and reviewers can apply the criteria differently. Asking an AI model "is this person a fit?" is faster, but the answer is hard to check. The model can invent requirements, inflate experience, or react to a name.

This workflow asks the model narrower questions and uses ordinary code to check and score the answers.

## How it works

```mermaid
flowchart TD
    A[Upload job description and resumes] --> B[Extract text from PDF or Word]
    B --> C[Remove names and contact details]
    C --> D[Claude lists the job requirements]
    D --> E{Is each requirement quoted from the job description?}
    E -- No --> F[Discard it]
    E -- Yes --> G[Claude rates each resume with evidence]
    G --> H[Code calculates the score]
    H --> I[Save the record]
    I --> L[Log the run]
    L --> J[Show the ranked report]
    J --> K[A person reviews and decides]
```

## Design decisions

| Decision | Reason |
|---|---|
| Requirements must quote the job description, and code checks each quote | Catches requirements the model made up |
| The model rates evidence, and code calculates the score | The same ratings always give the same score |
| Names and contact details are removed before resume text goes to the model | Reduces the chance of name-based bias |
| Missing minimum experience is flagged but doesn't change the score | Leaves that judgment to the reviewer |
| Requirements a resume can't show, such as travel, are listed but not scored | Avoids penalizing candidates for something they weren't asked |
| A 100% score, or too many discarded requirements, triggers a review notice | A result that looks too good may mean the input was wrong |

## Scoring

Required items count double. Each item is rated met (100%), partial (50%), or missing (0%).

```text
Requirement 1 (required,  weight 2): met      -> 2 x 1.0 = 2
Requirement 2 (required,  weight 2): partial  -> 2 x 0.5 = 1
Requirement 3 (preferred, weight 1): missing  -> 1 x 0.0 = 0

Score = 3 earned / 5 possible = 60%
```

| Score | Rating |
|---|---|
| 80% or more | Strong |
| 60 to 79% | Good |
| 40 to 59% | Partial |
| Below 40% | Limited |

Candidates at 70% or more are marked for the shortlist.

## When something goes wrong

The run stops with a specific message when:

- The job description or every resume has no readable text, such as a scanned image
- The job description file is also uploaded as a resume
- The document isn't a job description, or has no job title
- Fewer than three scorable requirements can be traced to the job description

If only some resumes are unreadable, the rest are scored and the report lists the files it skipped.

Resumes that share a filename are numbered, such as `resume (2).pdf`, so each one is scored from its own text.

When a live run fails, a separate error workflow logs the failure and sends an email alert.

## Run log

Every live run that finishes or fails adds one row to a data table named `run_log`. Each row also records the time, workflow name, and n8n run number. Example rows:

| Status | Role | Candidates screened | Files skipped | Failed step | Error message |
|---|---|---|---|---|---|
| success | AI Program Manager | 3 | 0 | | |
| failed | | 0 | 0 | Prepare Inputs | The job description has no readable text. |

A problem with logging doesn't block the report or the alert. Candidate results are kept separately in `resume_screenings`. The log has no candidate name column, but an error message can include a filename.

## Try it yourself

You need an n8n instance and an Anthropic API key. Runs use your own API credit.

1. In n8n, create a data table named `resume_screenings` with these columns:

   | Column | Type |
   |---|---|
   | `screened_at`, `job_reference`, `jd_requisition_id`, `role_title`, `candidate_name`, `file_name`, `rating`, `result_json` | String |
   | `shortlisted` | Boolean |
   | `match_percent` | Number |

2. Create a second data table named `run_log` with these columns:

   | Column | Type |
   |---|---|
   | `logged_at`, `status`, `workflow_name`, `execution_id`, `role_title`, `failed_step`, `error_message` | String |
   | `candidates_screened`, `files_skipped` | Number |

3. Import [`workflow/resume-screening-error-alert.json`](workflow/resume-screening-error-alert.json) as a new workflow. Select `run_log` in **Log Failed Run**. In **Email Error Alert**, add your Gmail credential and replace the placeholder address. Then publish it.
4. Import [`workflow/resume-screening.json`](workflow/resume-screening.json) as another workflow. Select `resume_screenings` in **Save Records** and `run_log` in **Log Successful Run**.
5. Add your Anthropic credential to **Claude Requirements Model** and **Scoring Model**, and a basic auth credential to **Resume Screening Form**.
6. In the workflow settings, set **Error Workflow** to the alert workflow, then publish.
7. Open the live form and submit the files in [`sample-data`](sample-data). Test runs in the editor don't trigger the error workflow.

| Sample file | Purpose |
|---|---|
| `job-description.pdf` | Fictional AI Program Manager role |
| `resume-maren-oakfield.pdf` | Written to be a close match |
| `resume-tobin-ashgrove.docx` | Written to be a partial match, and tests Word files |
| `resume-isolde-penwarrow.pdf` | Written to be a weak match |
| `job-description-image-only.pdf` | Has no readable text, so it triggers the error path |

## Known limitations

- **Name removal is best-effort.** It relies on the name being on the first line of the resume. If the first line is a heading such as "Resume", or includes a job title, the name isn't removed.
- **Scanned documents aren't supported.** There is no text recognition step.
- **Ratings can vary.** The score calculation is fixed, but the model may rate the same evidence differently between runs.
- **Hidden instructions aren't screened out.** White, tiny, or otherwise invisible text in an uploaded file can reach the model. [Input sanitization](docs/input-sanitization.md) is planned.
- **Accuracy hasn't been formally measured** against human reviewers.

## More detail

- [Project outline](docs/project-outline.md)
- [How the live demo works](demo/README.md)
- [Planned feature: input sanitization](docs/input-sanitization.md)
