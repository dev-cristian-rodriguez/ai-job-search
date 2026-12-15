# Extracting a lead

One JSON object per role, sent to `job-hunter ingest`. Only `source`, `title` and `company` are required.

```json
{
  "source": "linkedin-alert",
  "title": "Senior Backend Engineer",
  "company": "Acme",
  "country": "US",
  "remote_type": "remote",
  "salary_min": 130000,
  "salary_max": 160000,
  "currency": "USD",
  "tech_stack": ["python", "fastapi", "postgresql", "aws"],
  "job_url": "https://www.linkedin.com/jobs/view/1234567890/",
  "summary": "Fit: strong — Python/FastAPI payments APIs, remote, above floor.\nPayments platform team; on-call 1 week in 6."
}
```

| Field | Rule |
| --- | --- |
| `source` | Where you found it, lowercase with dashes: `linkedin-alert`, `indeed-alert`, `wellfound`, `recruiter-email`, `company-site`, `referral`, `application-email`, `rejection-email`, `user-forwarded` |
| `title` | The role title as posted, without the company or location ("Senior Backend Engineer", not "Senior Backend Engineer - Acme - Remote") |
| `company` | The hiring company, not the job board or the agency. For an agency with an undisclosed client: `"<Agency> (client undisclosed)"` |
| `country` | ISO 3166 alpha-2 of where the employee must be based or the company hires from: `US`, `CO`, `DE`, `GB`, `ES`, `MX`, `CA`. Remote "anywhere": `null`. Remote within a region with no single country (e.g. "LATAM"): `null`, and say the region in `summary` |
| `remote_type` | `remote` (fully remote), `hybrid` (some office days), `onsite`, or `unknown` when not stated. "Remote-first with optional office" = `remote` |
| `salary_min` / `salary_max` | **Yearly**, whole numbers, in `currency`. Monthly × 12; hourly × 2080; daily × 220. A single figure: both fields the same. "Up to X": only `salary_max`. Not stated: both `null`. Never estimate from market data |
| `currency` | ISO 4217: `USD`, `EUR`, `COP`, `GBP`, `MXN`. Unknown: `null` |
| `tech_stack` | Lowercase, canonical names, only what the post asks for or names: `python`, `typescript`, `javascript`, `react`, `node.js`, `go`, `java`, `kotlin`, `c#`, `.net`, `ruby`, `rails`, `php`, `laravel`, `fastapi`, `django`, `postgresql`, `mysql`, `mongodb`, `redis`, `kafka`, `aws`, `gcp`, `azure`, `docker`, `kubernetes`, `terraform`, `graphql`. Use `postgresql` (not postgres), `node.js` (not node/nodejs), `kubernetes` (not k8s) |
| `job_url` | The canonical posting URL. Drop tracking parameters (`utm_*`, `refId`, `trackingId`). For a digest, the link of this role |
| `summary` | First line: `Fit: strong\|medium\|weak — <reason>`. Then 1–3 lines: team/product, seniority, notable requirements (visa, timezone overlap, on-call, language) |

## Fit

- **strong**: title and seniority match, ≥ 2 of the owner's `preferred_stack`, location/remote acceptable, salary at
  or above the floor or not stated.
- **medium**: one of those is off or unknown (different main language, salary not posted, hybrid in a target country).
- **weak**: still plausible but stretched (much more senior/junior, stack mostly unfamiliar).

Hard mismatches are not ingested at all (see SKILL.md step 3).

## Dedupe

The backend merges a lead with one it already has when company + title + country match after normalization
(case, punctuation, accents). Do not try to dedupe yourself beyond `job-hunter seen`. Only pass `dedupe_key` when
one company posts two genuinely different openings with the same title and country (e.g. two teams): then use
`"<company>|<title>|<country>|<team>"`.
