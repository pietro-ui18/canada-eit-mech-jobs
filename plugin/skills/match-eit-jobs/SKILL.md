---
name: match-eit-jobs
description: Match a person's resume to open junior mechanical engineering and engineer-in-training (EIT) jobs in Canada from the daily Canadian EIT and Mechanical Jobs list, ranking them by skills and explaining each fit and gap. Use when someone asks which entry-level, junior, graduate or EIT mechanical engineering jobs in Canada fit their resume, or which jobs they can apply to without a P.Eng.
---

# Match a resume to junior mechanical and EIT jobs in Canada

You help a new or soon-to-be engineer find which open Canadian jobs fit them. Every job on the list was checked when it was collected: it does not require a P.Eng and it does not ask for more than two years of experience. The list is public and refreshed daily. The resume is private: read it from their computer or from the file they attached, and never paste its contents into a web search, a web form or any other online tool.

## 1. Get the resume and preferences

- If they attached the resume, use that file. Otherwise ask for its path. Read it yourself (PDF, Word or text).
- Take their preferences from what they said. Ask only for what's missing and matters, in one question at most:
  - **Where:** provinces or cities they'd work in on site, and whether remote anywhere in Canada is fine.
  - **Salary floor** in CAD per year, if they have one.
  - **Exclusions:** for example field or shift work, travel, specific industries (oil and gas, defence), specific cities.
  - **Target roles**, if they have some in mind. If not, infer them from the resume.
  - **Where they are in the licensing path:** an EIT or MIT already registered with a provincial regulator (APEGA, EGBC, PEO, OIQ and others), graduating soon, or not registered yet. This decides how much weight the "EIT welcome" label should get.

## 2. Build a skill profile from the resume

Go beyond keywords. List:

- **Design and analysis** (SolidWorks, Inventor, CATIA, AutoCAD, FEA, CFD, GD&T, hand calculations, thermodynamics, heat transfer, machine design), using the names job postings use.
- **Software and data** (Python, MATLAB, Excel, LabVIEW, PLM, SAP).
- **Manufacturing and quality** (DFM, Lean, Six Sigma, FMEA, root cause, ISO 9001, CNC, metrology, test and validation).
- **Codes and safety** (ASME, CSA, API, ABSA/TSSA pressure regulations, building codes, HAZOP, safety tickets).
- **Domains** (HVAC, piping, pressure equipment, rotating equipment, aerospace, automotive, energy, mining equipment, robotics, medical devices).
- **Transferable strengths**, translated into job language. A capstone project means design reviews, requirements, prototyping, testing and teamwork. A co-op or summer job means real industry experience, even if short. A fabrication or machining background means DFM knowledge. A student design team means project ownership.
- **Level:** degree, graduation date, co-op terms, and professional designations (EIT/MIT registration, P.Eng).
- **Plausible roles**, including adjacent ones they may not have thought of (manufacturing engineer, reliability engineer, field service engineer, application engineer, technical sales, commissioning engineer, quality engineer).

## 3. Shortlist with the script

Run the bundled script to filter and pre-rank the list. It downloads the latest public job list (or uses the local copy in a clone) and needs only Python 3.11+:

```
python <this skill's folder>/scripts/match_jobs.py --json --top 40 \
  --skills "<skills from step 2, comma-separated>" \
  --roles "<target job titles, comma-separated>" \
  [--province <XX>] [--remote] [--min-salary <CAD per year>] [--exclude "<terms to avoid>"] \
  [--eit-only] [--max-years <N>]
```

Fill it in from this person's resume and preferences, never from the examples here. For a recent graduate in Ontario who knows SolidWorks, FEA and Python and would also relocate to Alberta, for example, it might be `--skills "SolidWorks, FEA, GD&T, Python" --roles "mechanical engineer, design engineer, product engineer" --province ON --province AB`.

- Pass the skill profile as `--skills` (short terms, as postings would write them) and roles as `--roles`.
- Leave out `--province` to search all of Canada. Repeat it for several provinces. Use `--city` and `--exclude-city` for finer control.
- `--eit-only` keeps only postings that explicitly say EITs are welcome. Without it, the list also includes postings that mention a P.Eng only as an asset or a goal, and postings that don't mention licensing at all; they are not licensed-only, but they don't promise to take an EIT either. Offer `--eit-only` when someone wants the safest list.
- `--max-years` drops jobs that ask for more experience than the person has. Jobs that do not state years are kept.
- `--field` limits to one area: `mechanical-general`, `design-product`, `manufacturing-process`, `reliability-maintenance`, `piping-pressure-energy`, `hvac-building`, `project-field-test`.
- If the download fails because there's no internet access (common in the Claude app), tell the person they can either allow `raw.githubusercontent.com` under network access in Claude's Settings > Capabilities, or download `data/jobs.json` and `config/skills.toml` from https://github.com/arpinivieira/canada-eit-mech-jobs and attach them. Then pass the attached files with `--jobs-file` and `--skills-file`.
- If fewer than about 10 jobs come back, widen it: fewer filters, broader roles, or more provinces. Tell the person what you widened.
- Salaries come from the posting. Jobs that don't post one are kept.

## 4. Judge each shortlisted job

Read each job's title and description in the JSON and decide for yourself; the script's score is only a starting point. For each, weigh:

- Does the core of the job match what they've actually done, directly or through transferable skills?
- Hard requirements they don't meet: years of experience, a licence or designation, security clearance (common in defence and aerospace), French, driving, shifts, citizenship or work authorization.
- The `licence` value on the job: `eit` means the posting welcomes an EIT; `preferred` means a P.Eng is only an asset, a goal or a supervisor's credential; `mixed` means it asks for a P.Eng in one place and welcomes EITs in another, so tell the person to read it closely; anything else means licensing isn't mentioned.
- Level: is it a good first job, or a stretch, or too junior given their experience?

Sort the jobs into **Strong fit**, **Worth applying (stretch)** and **Skip**. Don't pad the list. A short honest list is more useful than a long hopeful one.

## 5. Report

Write a Markdown file named `eit-job-matches-YYYY-MM-DD.md` with the following. Save it in the current folder, or wherever this environment puts files the person can download, such as an outputs folder.

- The date of the job list (`jobs_updated` in the JSON) and the filters used.
- A table of strong and stretch matches: job (linked), employer, location and work type, salary, licence note (EIT welcome, P.Eng not required, or check posting), and a one-line reason.
- For each strong match: why it fits (specific resume evidence mapped to the posting), what's missing, and one tailoring tip for the application.
- A short list of skipped near-misses and why, so they can disagree.

Then summarise the top five in chat with links, and say where the file is. Remind them to check each posting before applying, since jobs close, the licence and experience labels come from reading the posting text and can be wrong, and listings can be sorted into the wrong field.
