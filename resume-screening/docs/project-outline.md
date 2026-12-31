# Project Outline: Resume Screening

## Objective

Give a hiring reviewer a ranked, evidence-based starting point that they can check line by line.

## Scope

| Included | Not included |
|---|---|
| One job description and one or more resumes per run | Connecting to an applicant tracking system |
| Text-based PDF and Word (.docx) files | Scanned or image-only files |
| Scored report, saved record, run log, and failure alert | Contacting, rejecting, or advancing candidates |

## Workflow stages

| Stage | n8n nodes | Done by |
|---|---|---|
| Intake | Resume Screening Form, Normalize Files, Route by File Type | n8n |
| Text extraction | Extract PDF Text, Unzip Word File, Extract Word Text | n8n |
| Privacy and input checks | Prepare Inputs | Code |
| Requirements | Extract Requirements | Claude |
| Quote check | Fan Out Resumes | Code |
| Rating | Score Candidate | Claude |
| Scoring | Compute Scores | Code |
| Record, log, and report | Save Records, Build Report, Log Successful Run, Show Results | n8n and code |
| Failure handling | On Workflow Error, Log Failed Run, Email Error Alert (separate workflow) | n8n |
| Decision | Outside the workflow | A person |

## Risks and controls

| Risk | Control | What remains |
|---|---|---|
| The model invents a requirement | Every requirement must quote the job description | A real quote can still be misread |
| The model inflates experience | The prompt requires evidence and forbids stronger wording | The evidence isn't checked by code |
| Name or location bias | Personal details are removed first | Unusual resume layouts can get through |
| Wrong file uploaded | Checks for duplicates, document type, and job title | An unrelated job description would still run |
| A failure goes unnoticed | A separate workflow logs the failure and sends an alert | Canceled runs aren't logged |
| Hidden instructions in an uploaded file | Code calculates the score, and a person decides | Hidden text still reaches the model until [input sanitization](input-sanitization.md) is built |
| Too much trust in the score | Evidence, warnings, and a review notice in the report | The reviewer has to read them |

## Next improvements

1. Screen files for hidden text and Unicode tricks. See [input sanitization](input-sanitization.md).
2. Remove names that aren't on the first line.
3. Compare ratings with human reviewers on a fictional test set.
4. Check that quoted evidence actually appears in the resume.
5. Add a public demo that uses only the fictional samples.
