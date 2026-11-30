# Changelog

What each release added, and why. Each item links to the pull request that made it; the reasons for every change to the plan are in [docs/project-spec.md](docs/project-spec.md), "Changes to the spec".

## v1.0.0: 2026-11-30

The first complete version: milestones weeks 0 to 9 of the spec.

### Generator (weeks 1 and 2)

- 40,000 adult hospital patients from a seed, in a closed cohort over 2016–2025: demographics, six chronic conditions with Dutch prevalence (CBS), visits, medicines and lab results, with explicit clinical rules ([#12](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/12), [#13](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/13), [#14](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/14), [#15](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/15)).
- Five drug–lab interactions planted at known rates, and a hyperkalaemia formula whose coefficients are known, so the analysis and the model have a right answer.
- Byte-identical output for the same seed, config and lock file, proved by a SHA-256 manifest.

### Database, marts and questions (weeks 3 to 5)

- The `ehr` schema in PostgreSQL 16, identifiers apart in `ehr_identity`, constraints that refuse impossible rows, a loader that checks the manifest and loads in one transaction, and a data dictionary tested against the database ([#16](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/16)).
- Pseudonymized marts with dbt, keyed pseudonyms computed outside the database, new row keys ([#17](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/17)).
- Drug–lab events, the RAAS-start cohort and the rule baseline score; questions 1, 3, 5, 6 and 7 answered ([#18](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/18)).

### Prediction model (week 6)

- A logistic regression for hyperkalaemia after a RAAS-inhibitor start, split by patient, against the rule score; every planted effect recovered; a model card ([#20](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/20)).

### Access control (week 7)

- Roles, grants and row-level security inside the database; re-linking by the steward only, logged; `marts_public` with small-cell suppression; a publish step that copies only `marts_public` ([#21](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/21)).

### App and hosting (week 8)

- The Streamlit app, public by default and local behind a role switcher; the hosted database on Neon holding only `marts_public`; the app deployed on Streamlit Community Cloud ([#22](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/22), [#23](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/23), [#24](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/24)).

### Governance pack (week 9)

- Pseudonymization, Art. 25 mapping, threat model and DPIA, each claim tied to a test that `tests/test_governance.py` checks exists; the README as the front page.
- The legal documents (DPIA, Art. 25 mapping, model card) drafted by the assistant, then reviewed and accepted by the owner on 2026-11-30; the model card's EU AI Act text checked against EUR-Lex by the owner.

### Known open items

- ICD-10 titles wait for the WHO's written answer; ATC and LOINC names for the owner's reading of their terms.
- No retention period or real authentication. (The pseudonym key was rotated once on purpose before the release, [#26](https://github.com/nikolasch2002-bit/Synthetic-EHR-Privacy-by-Design/pull/26); the log is in [governance/pseudonymization.md](governance/pseudonymization.md). This line first said it had not been, and was corrected after the release.)
