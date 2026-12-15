# Recognizing a rejection

A rejection closes the application. Be sure before you record one: a wrong rejection hides a live opportunity.

## Is a rejection (any language)

- "decided to move forward with other candidates", "not to move forward with your application"
- "we will not be progressing your application", "unable to offer you a position", "the position has been filled"
- "after careful consideration … unfortunately …"
- "we've decided to pursue candidates whose experience more closely matches"
- "hemos decidido continuar con otros candidatos", "no continuarás en el proceso", "no fue seleccionado/a",
  "lamentamos informarte"
- An applicant-tracking status email (Greenhouse, Lever, Workday, Ashby, SmartRecruiters) with "Not selected",
  "Rejected", "No longer under consideration", "Position closed"

## Is NOT a rejection

- "We received your application" / "under review" → confirmation (SKILL.md step 4)
- "The role is on hold" / "hiring paused" → `note`, status unchanged
- "Not a fit for this role, but we'd like to talk about another one" → `reply_detected` on this application, plus a
  new lead for the other role. Only reject this one if the email says so explicitly.
- Job-board digests or "this job is no longer accepting applications" for a job the owner never applied to (status
  `discovered` or `tailoring`) → move it to `archived` with a `status_changed` summary "Posting closed", not
  `rejected`.
- Newsletters about rejection, or a recruiter's "keep in touch" without a decision.

## Summary to record

`"<Company>: <their reason, quoted or paraphrased in one line>"`, or `"<Company>: no reason given"`. Add the stage
if the email says it ("after the technical interview"). Never include the recruiter's personal contact details.
