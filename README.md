# Synthetic EHR + “Privacy-by-Design”

[![CI](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/actions/workflows/ci.yml/badge.svg)](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/actions/workflows/ci.yml)

A synthetic electronic health record of 40,000 patients (visits, diagnoses, medicines, lab results), generated from a seed by explicit clinical rules, with a normalized source schema, pseudonymized analytical marts, a statistical model, a two-mode app, and a governance pack in which every control has a test behind it.

**Every row is fake, and it is protected as if it were real.** No real person's data is used at any stage; the data is regenerated from the seed and never committed. Built as if the data were real patients' data.

**Live app** (public view, suppressed aggregates only): <https://synthetic-ehr-privacy-by-design-ucswktrx7cpdpshaaboc9n.streamlit.app>. It sleeps when unused; the first load can take a few seconds.

## Local mode: the database decides what each role sees

The public app shows aggregates only. Run it locally and a role switcher appears; every page then asks the database as that role, and the database decides what comes back.

A clinician asks for the cohort builder, which reads the pseudonymized marts. Refused: clinicians read only the identifiable record of the patients they treat.

![Local mode, role clinician_internal_medicine: the cohort builder is refused by the database, "permission denied for schema marts".](docs/images/local-clinician-refused.jpg)

A researcher asks for the patient timeline, which needs identities. Refused again: researchers read only pseudonymized data.

![Local mode, role researcher: the patient timeline is refused by the database, "permission denied for schema ehr_identity".](docs/images/local-researcher-timeline-refused.jpg)

The same researcher builds a cohort from the marts: aggregate counts only.

![Local mode, role researcher: the cohort builder with hypertension selected, 14,034 patients, and a bar chart by age band.](docs/images/local-researcher-cohort.jpg)

The patient timeline itself is not shown here: it is identifiable, and this project keeps per-patient data out of the repository even though it is fake (spec, "Data"). Run local mode to see it as a clinician or the data steward.

## Architecture

```mermaid
flowchart TB
    gen["Generator<br/>config + seed → CSV + SHA-256 manifest"]
    ehr["ehr: clinical record<br/>ehr_identity: identifiers, kept apart"]
    marts["marts: star schema<br/>keyed pseudonyms, age bands, regions"]
    pub["marts_public<br/>aggregates, counts below 10 suppressed"]
    host["Hosted database (Neon)<br/>marts_public only"]
    app["Public app (Streamlit Cloud)<br/>public_app login only"]
    local["Local app<br/>role switcher, timeline"]
    ml["Prediction model<br/>predictions stay in the database"]
    gen -->|"loader: manifest checked, one transaction"| ehr
    ehr -->|"dbt + pseudonyms (key outside the database)"| marts
    marts --> pub
    marts --> ml
    pub -->|"publish: marts_public and nothing else"| host
    host --> app
    ehr --> local
    marts --> local
```

Trust boundaries: (1) identifiers only for clinicians of the treating department and the steward; (2) researchers read only the marts; (3) the public role reads only `marts_public`; (4) the internet sees only what `public_app` can read; (5) only suppressed aggregates leave this computer. Each is checked by a test: [governance/threat-model.md](governance/threat-model.md).

## What it answers

Results from the full 40,000-patient run, every number written by the run itself: [analytics/RESULTS.md](analytics/RESULTS.md).

- **Cohorts** by condition, age band and sex, and the most common combinations of six chronic conditions.
- **Drug–lab interactions, found against what the generator planted:** hypokalaemia on a diuretic in 7.85% of tests (planted 8%), INR above 4 on warfarin 8.00% (8%), ALT above 3× the upper limit after a statin start 1.75% (2%), metformin continued with eGFR below 30 in 31.08% (30%); every planted hyperkalaemia outcome found exactly.
- **HbA1c after metformin starts:** a fall of 9.5 mmol/mol (planted: 10).
- **Data quality:** no visit, diagnosis or test after death, no value outside physiological limits.

## The prediction model

One logistic regression predicting hyperkalaemia (K⁺ ≥ 5.5 mmol/L) in the 30 days after a RAAS-inhibitor start, split by patient, fitted on the training set only, against a hand-written rule score.

| Test set | AUROC | Brier score |
| --- | ---: | ---: |
| Logistic regression | 0.7227 | 0.0465 |
| Rule score | 0.6748 | 0.0491 |

All 11 coefficients are consistent with the planted values (within their 99% interval): [ml/RESULTS.md](ml/RESULTS.md). The split is drawn over the pseudonyms, so these numbers are from the split after the first key rotation; before it, AUROC was 0.766 against 0.735 ([pseudonymization.md](governance/pseudonymization.md), "Rotation log"). It is a statistical model of this project's own fake data: **it learns the generator, not medicine**, and says nothing about real patients. Model card: [governance/model-card.md](governance/model-card.md).

## Governance pack

Every document names the code or test behind each claim, and `tests/test_governance.py` checks that each named test exists.

| Document | What it covers |
| --- | --- |
| [data-dictionary.md](governance/data-dictionary.md) | Every column: meaning, type, allowed values, personal-data class, readers; tested against the database both ways |
| [access-control.md](governance/access-control.md) | Roles, the role × object matrix (tested cell by cell), row-level security, re-linking and its audit, suppression |
| [pseudonymization.md](governance/pseudonymization.md) | Keyed HMAC-SHA-256 pseudonyms, why a plain hash is not enough, the key, re-linking, rotation |
| [privacy-by-design.md](governance/privacy-by-design.md) | GDPR Art. 25: each Art. 5 principle, what the system does, and where |
| [threat-model.md](governance/threat-model.md) | STRIDE over the five trust boundaries; what is not controlled says so |
| [dpia.md](governance/dpia.md) | A DPIA-style checklist (Art. 35(7)) for the scenario "this holds real patient data" |
| [model-card.md](governance/model-card.md) | The model's intended use, data, method, limits and regulatory position |

The legal documents (DPIA, Art. 25 mapping, model card) were drafted by the assistant and reviewed and accepted by the owner; each says so at the top, and the model card's AI Act section was checked against EUR-Lex.

## Run it yourself

Needs Python with [uv](https://docs.astral.sh/uv/) and Docker. Put three settings in `.env` (gitignored): `POSTGRES_PASSWORD`, `DATABASE_URL=postgresql://ehr_admin:<password>@127.0.0.1:5433/synthetic_ehr`, and `PSEUDONYM_KEY` (64 hex characters: `python -c "import secrets; print(secrets.token_hex(32))"`). Then:

```
python -m uv sync
docker compose up -d --wait
python -m uv run python -m generator
python -m uv run python -m loader
python -m uv run python -m transform
```

That generates 40,000 patients (about 2.5 minutes), loads them with their protections, and builds the marts with their dbt tests. Then, as you like: `python -m uv run python -m analytics` (the questions), `python -m uv run python -m ml` (the model), `python -m uv run pytest` (the tests), and the app:

```
python -m uv run streamlit run app/streamlit_app.py
```

`python -m uv run python -m publish` copies `marts_public`, and nothing else, to the hosted database named by `HOSTED_DATABASE_URL`; it refuses a target that holds anything more.

The app starts in its public mode. For local mode, set `APP_MODE=local` first (PowerShell: `$env:APP_MODE="local"`; Bash: `APP_MODE=local python -m uv run streamlit run app/streamlit_app.py`). The same seed, config and `uv.lock` give byte-identical data: check with `sha256sum -c manifest.sha256` in `data/`.

## Decisions

The spec is the source of truth: [docs/project-spec.md](docs/project-spec.md), with every change and its reason in "Changes to the spec". Decision records: [PostgreSQL and dbt](docs/adr/0001-postgres-and-dbt.md), [clinical scope](docs/adr/0002-clinical-scope.md), [Streamlit with a hosted/local split](docs/adr/0003-streamlit-hosted-local.md), [population and hosted data](docs/adr/0004-population-and-hosted-data.md). The clinical rules and the sources of their numbers: [docs/clinical-rules.md](docs/clinical-rules.md).

## Code sets and their terms

Only bare codes are used, without official names, until their terms of use are settled.

- **ICD-10** codes (diagnoses) from the WHO's ICD-10, 2019 edition. © World Health Organization. Titles are not included while the WHO's written answer on its terms is awaited.
- **ATC** codes (medicines) from the WHO Collaborating Centre for Drug Statistics Methodology, Oslo, used with reference to the Centre ([terms](https://atcddd.fhi.no/copyright_disclaimer/)).
- **LOINC** codes (lab tests) from the Regenstrief Institute, available at no cost under its licence ([loinc.org/license](https://loinc.org/license/)). LOINC® is a registered United States trademark of Regenstrief Institute, Inc.

The project's own labels ("ramipril", "potassium", "heart_failure") are not taken from these code sets.
