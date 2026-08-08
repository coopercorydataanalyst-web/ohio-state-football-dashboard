# Ohio State Football Intelligence Lab

An independent Streamlit analytics project for comparing Ohio State football seasons, roster construction, situational personnel, draft output, and a transparent 2026 Monte Carlo outlook.

## What the dashboard answers

- Which recent roster-year was the strongest overall, on offense, on defense, and on third down?
- How does the 2026 roster compare with recent Ohio State benchmarks?
- Based on the data—not observed coaching substitutions—which players should form the strongest personnel group for third-and-long, third-and-short, goal line, backed-up, two-minute, man, zone, nickel, and short-yardage situations?
- Which draft classes were strongest, and how does the modeled 2026 class compare?
- How far is the 2026 team most likely to advance, and how sensitive is that forecast to assumptions?

## Important analytical guardrails

- Official Ohio State statistics and roster notes are separated from model outputs.
- Public box scores do not identify every man-coverage or zone-coverage call. Coverage results are therefore labeled **modeled scheme-fit**, not verified play-call grades.
- Recommended lineups are optimization scenarios built from public roster roles, player production evidence, and team-context efficiency. They are not an official depth chart or a claim about who coaches actually deployed.
- The season forecast is a planning simulation, not a betting model or guarantee.
- The Block O is used for identification in an independent portfolio project. Ohio State marks belong to The Ohio State University.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py --server.port 8505
```

Primary sources: Ohio State Athletics official 2026 roster and spring notes, official cumulative statistics archive, and the published 2026 schedule. Additional model assumptions are documented inside the app.
