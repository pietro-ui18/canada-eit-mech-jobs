# Canadian EIT and Mechanical Jobs

Open junior mechanical engineering jobs in Canada, and any engineering job open to an **engineer-in-training (EIT)**, that **do not require a P.Eng**. Free and open source.

Most job boards make you read every posting to find out whether it wants a licensed engineer. This list reads the posting for you, once a day, and keeps only the jobs a new graduate or EIT can actually apply to.

## What it does

- **Updates every morning** from Job Bank Canada and a list of employer career sites (see `config/employers.toml`).
- **Keeps only** jobs that:
  - have a junior mechanical or EIT-level title (no "Senior", "Lead", "Manager", "P.Eng", or "II"/"III" rungs, except "Engineer in Training II");
  - **do not require a P.Eng** or a provincial equivalent (APEGA, EGBC, PEO, OIQ and so on), judged from the full posting text;
  - **do not ask for more than 2 years of experience** (for a range such as "2-3 years", the lower number counts);
  - for a broad title like "Project Engineer", mention mechanical engineering in the posting.
- **Leaves out** software and IT, trades and technicians, students, interns and co-ops, and titles that name another discipline (civil, electrical, chemical and so on) unless they also say mechanical.
- **Labels the licence wording** on each job:
  - **EIT welcome**: the posting says EITs, members-in-training or engineers-in-training are welcome or eligible.
  - **P.Eng not required**: a P.Eng is mentioned only as an asset, a goal the employer will support, or a supervisor's credential.
  - **Check posting**: it asks for a P.Eng in one place and welcomes EITs in another.
  - **Not stated**: licensing isn't mentioned. That may mean no licence is needed, but the posting doesn't say so, so check before you assume it.
- **Sorts jobs into seven fields**: mechanical engineer and EIT roles, design/product/aerospace, manufacturing and process, reliability/maintenance/integrity, piping/pressure equipment/energy, HVAC and building mechanical, project/field service/test. A job can be in more than one.
- **Shows** province, salary (the posted minimum, converted to a yearly figure), years of experience asked, and a link to the original posting. Skills (SolidWorks, FEA, GD&T, ASME codes and so on) are tagged for matching.
- **Matches your resume** (optional): an AI skill ranks the jobs against your resume and explains why each fits and what you're missing. The scripts in this project only read your resume from your disk and never upload it anywhere. If you use the skill in an AI app, the app itself receives the resume like any other file you attach to it.

<!-- JOBS:START -->

No jobs yet. Run the **Update jobs** workflow (Actions tab) once to fill this in.

<!-- JOBS:END -->

## Read this before you trust a label

The licence and experience labels come from pattern matching on the posting text. They are a fast first filter, not a verdict.

- Postings are inconsistent. Some write "P.Eng. an asset" in one line and "must be registered" in another. The check errs toward dropping a posting that plainly says a P.Eng is required, and toward keeping one whose wording is unclear (labelled **Check posting** or **Not stated**). Always read the posting.
- Some employers call the EIT stage something else (member-in-training in Alberta and Saskatchewan, *ingénieur junior* in Québec). Those are recognized, but a regional term nobody has tried yet may be missed. Open an issue with the posting.
- Co-ops, internships and summer jobs are excluded on purpose, because this list is for after graduation. Delete the patterns under `student_titles` in `config/fields.toml` if you want them.
- Technologist and technician roles are excluded too. They are not EIT jobs. Delete them from `[exclude]` if you want them.
- The list only covers Job Bank and the employers in `config/employers.toml`. It does not read LinkedIn, Indeed or Glassdoor. Many consulting firms and manufacturers post only there, so use this list alongside those, not instead of them.
- Salary figures are the posted minimum. When a posting gives an hourly rate, the yearly figure is a rough estimate from the posted hours.

## Run it yourself

You need Python 3.11 or newer. There are no other dependencies.

```
python -m unittest                        # the tests
python -m eitjobs.update --keywords 2 --max-details 20    # a small local run
python -m eitjobs.update                  # a full run
```

A full run reads about five seconds per new posting. Every request waits politely and each site's `robots.txt` rules are kept. To run it every morning for free, fork this repository and enable the **Update jobs** workflow in the Actions tab. It runs the tests, collects jobs and commits the result.

### Change what it looks for

Everything is in `config/`:

- `fields.toml`: the title rules, the experience limit (`max_years`) and the fields with their Job Bank searches.
- `employers.toml`: employer career sites. Add a Workday, SuccessFactors or SmartRecruiters employer by copying an entry. The entries marked "not run yet" were added from public career-site addresses; if a run logs one as failed, fix its address or delete it.
- `skills.toml`: the skills tagged on each job and looked for in a resume.

It is a small change to point this at another discipline: edit `fields.toml` and the eligibility rules in `eitjobs/eligibility.py`.

### Match a resume

`plugin/skills/match-eit-jobs` is a skill for Claude Code and the Claude app. It builds a skill profile from your resume, runs `scripts/match_jobs.py` to shortlist, then judges each job and writes a report. `claude-app/match-eit-jobs.zip` is the same skill packaged for upload in the Claude app (rebuild it with `python tools/build_claude_skill.py` after changing the skill).

You can also run the script on its own with no AI:

```
python plugin/skills/match-eit-jobs/scripts/match_jobs.py --skills "SolidWorks, FEA, GD&T, Python" \
  --roles "mechanical engineer, design engineer" --province ON --province AB --eit-only
```

## Data

`data/jobs.json` and `data/jobs.csv` hold every open posting that passed. `data/skipped.json` keeps a short record of the postings that were checked and dropped, with the reason, so they aren't read again tomorrow and so you can see why a job is missing.

## Contributing

Misread postings are the most useful reports. Open an issue with the link and what it should have been, or send a pull request that adds a test case to `tests/test_eligibility.py` and fixes the rule.

## Credits and licence

MIT licence. Built from [Canadian STEM Jobs](https://github.com/arpinivieira/canada-stem-jobs), which covers science jobs in general. Job data comes from Job Bank Canada and employer career sites, and each posting links back to its source.
