# Tailoring a resume

Input: the base resume (`job-hunter resume-base`) and the opportunity (`job-hunter show <id>`).
Output: a complete resume in Markdown, same structure as the base, saved with `job-hunter resume-save`.

## Allowed

- Reorder sections, roles' bullet points and the skills list so the most relevant come first.
- Rewrite the headline/summary (2–3 lines) for this role, using only facts from the base resume.
- Rephrase a bullet to use the posting's vocabulary **when it describes the same thing** ("REST APIs" → "HTTP APIs";
  "PostgreSQL" stays "PostgreSQL").
- Drop or shorten bullets that are irrelevant, to keep it to ~1–2 pages.
- Keep every metric exactly as written in the base resume.

## Not allowed

- Adding a skill, tool, language, framework, certification, degree, employer, title, date or metric that is not in
  the base resume, even if "probably true" or "easy to learn".
- Inflating scope ("contributed to" → "led"), seniority, team size or impact.
- Changing dates, job titles or company names.
- Keyword stuffing, hidden text, or white-on-white text.

## tailoring_notes

One short paragraph, recorded with the resume:

```
Emphasized: payments APIs at Payments Co, FastAPI, PostgreSQL performance work.
Reordered: skills (Python, FastAPI, PostgreSQL first); moved the AWS bullet up.
Gaps (not in base resume, NOT added): Kafka, Terraform.
```

The gaps line is the most useful part for the owner: it tells them what to prepare or address in a cover note.

## Check before saving

Diff the tailored resume against the base: every noun phrase that names a technology, employer, title, degree, date
or number must appear in the base resume. If one does not, remove it.
