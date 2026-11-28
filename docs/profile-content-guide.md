# Profile Content Guide

The source of truth for career facts and copy conventions on the website (`app/templates/profile.html`) and resume (`generate_resume.py` → `app/staticfiles/about/files/Vinay_AD_AI_Architect.pdf`). Keep both files in sync with this guide; the RAG chat ingests both on every deploy.

## Career facts

| Period | Role | Company — location |
|---|---|---|
| Nov 2026 – Present | Associate Director | Illumina — Bengaluru, India |
| Jul 2023 – Nov 2026 | Solution Architect | GyanSys — Chennai, India |
| Sep 2022 – Jun 2023 | Python Lead Developer | Solaris Softlabs — Chennai, India |
| Oct 2021 – Aug 2022 | Senior Technical Lead | Kimeka — Chennai, India |
| Aug 2019 – Oct 2021 | Technical Lead | Future Focus Infotech — Chennai, India |
| Nov 2012 – Aug 2019 | Programmer Analyst → Senior Associate | Cognizant — Chennai, India & Bentonville, AR |

- Illumina start date: 16 Nov 2026. Last working day at GyanSys: 9 Nov 2026.
- Total experience: **14+ years** (since Nov 2012). Use "14+", never "~14".
- Team leadership: **10+ years** (since around 2016).
- Cognizant tenure: about 6.5 years. Never state it as 7 years.
- Cognizant title progression: Programmer Analyst → Senior Associate (not "Senior Developer").
- Education: M.S. in Software Engineering — VIT University, Vellore, India.

## Positioning

- Headline: **Associate Director & AI Solution Architect**
- Badge / tagline: **Associate Director · AI Engineer · Solution Architect**
- Resume subtitle: **Associate Director | AI Engineer & Solution Architect | Python · Cloud · GenAI**
- Contact section is networking-oriented ("Let's Connect"), not available-for-hire.
- Resume file: `Vinay_AD_AI_Architect.pdf`. `files/Vinay_12Y_Solution_Architect.pdf` is kept as a historical reference only; do not edit.

## Writing style

- **Spelling:** British throughout: recognised, optimisation, containerisation, organisation, *practise* (verb) / *practice* (noun).
- **Ranges:** en dash, e.g. "Jul 2023 – Nov 2026", "30–40". Renders correctly in the ReportLab Helvetica PDF.
- **Company–location separator:** spaced em dash, e.g. "GyanSys — Chennai, India".
- **Case:** sentence case in body text and skill lists; title case only in badges and headings.
- **Voice:** first person in prose paragraphs ("I have led…"); no pronouns in bullets.
- **Terms:** "generative AI" ("GenAI" only where space is tight; never "Gen AI"); "shell script" in lower case.
- **Numbers:** spell out one to nine in prose ("three concurrent projects"); numerals for metrics ("20+ endpoints", "70%").
- **Bullets:** lead with a strong verb, avoid filler ("measurably", "industry-leading", "for business consumption"), and don't repeat the same achievement in two sections.

## Updating

1. Edit `profile.html` and `generate_resume.py` together.
2. Run `python generate_resume.py` and check the PDF still fits on 2 pages.
3. Merge to `main`; the deploy workflow re-runs RAG ingest automatically.
