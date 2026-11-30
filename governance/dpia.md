# Data protection impact assessment (DPIA-style checklist)

> **Drafted by the assistant; reviewed and accepted by the owner, 2026-11-30.** A legal note, not legal advice. Written for the scenario **"this system holds real patient data"**; the data is in fact entirely fake, generated from a seed, and no real person's data has been used at any stage. Article numbers refer to the GDPR (Regulation (EU) 2016/679). Points marked *to verify* need checking against the law's text or a privacy officer before they are relied on.

## Is a DPIA needed?

Yes, in the real-data scenario. Art. 35(1) requires one where processing is likely to result in a high risk, and Art. 35(3)(b) names large-scale processing of special categories of data, which include data concerning health (Art. 9(1)). This system would hold the health records of tens of thousands of patients. *To verify:* the Dutch supervisory authority's list of processing that always needs a DPIA (Art. 35(4)).

## (a) The processing and its purposes (Art. 35(7)(a))

| | |
| --- | --- |
| **Data subjects** | Adult hospital patients (the cohort: 40,000), and clinicians (names, department) |
| **Data** | Identifiers (name, MRN, exact birth date, address); health data (diagnoses, visits, medicines, lab results, death); derived data (pseudonyms, model predictions). Every column is classed in [data-dictionary.md](data-dictionary.md) |
| **Purposes** | 1. Care: clinicians see the record of the patients they treat. 2. Research and quality: analysts study cohorts, drug–lab interactions and a risk model on pseudonymized data. 3. Public information: suppressed aggregate counts on a public website |
| **Recipients** | Clinicians of the treating department; researchers; the data steward; the public (aggregates only); a database hosting provider (aggregates only) |
| **Flow** | Generator → source schemas (identifiers apart) → pseudonymized marts → suppressed public layer → hosted database → public app ([docs/project-spec.md](../docs/project-spec.md), "Architecture") |
| **Legal basis** | *To verify:* care under Art. 6(1)(c) or (e) with Art. 9(2)(h); research under Art. 9(2)(j) with the safeguards of Art. 89(1), and the Dutch implementing act (UAVG) |

## (b) Necessity and proportionality (Art. 35(7)(b))

| Question | Answer | Where |
| --- | --- | --- |
| Is each item of data needed for its purpose? | Identifiers only for care, kept apart; research works without them; the public sees counts only | [access-control.md](access-control.md) |
| Could less identifying data serve research? | Yes, and it does: birth year not date, age bands, province not address, keyed pseudonyms | [pseudonymization.md](pseudonymization.md) |
| Does anything leave the organisation? | Only suppressed aggregates, to the hosted database | `tests/test_hosted.py::test_the_hosted_database_holds_only_marts_public` |
| How long is data kept? | *Not decided:* no retention period is set. Must be, before real data | [privacy-by-design.md](privacy-by-design.md), "(e) Storage limitation" |
| Are data subjects informed, and can they use their rights (Art. 12–22)? | *Not covered by this system:* the hospital's patient information and request process | — |

## (c) Risks to the rights and freedoms of data subjects (Art. 35(7)(c))

| # | Risk | Likelihood without measures | Severity |
| --- | --- | --- | --- |
| R1 | Staff read the records of patients they do not treat | High | High: health data, possible discrimination or distress |
| R2 | A patient is re-identified from research data | Medium | High |
| R3 | A patient is recognised from a small public count | Medium | High |
| R4 | Re-linking a pseudonym to a person goes unnoticed or is abused | Medium | High |
| R5 | Identifiable data leaks to the internet through the public app or the hosted database | Medium | Very high: public and permanent |
| R6 | A secret (database password, pseudonym key) leaks through the code repository | Medium | High: opens R1 to R5 |
| R7 | Wrong data harms decisions (e.g. a broken load, a wrong model) | Medium | High in care; the model is not for care |

## (d) Measures (Art. 35(7)(d))

Each measure names the file or test that implements it; `tests/test_governance.py` checks that every named test exists.

| Risk | Measure | Implemented and checked by |
| --- | --- | --- |
| R1 | Row-level security: a clinician sees only the patients its department treats | [security/ehr_access.sql](../security/ehr_access.sql); `tests/test_access.py::test_a_clinician_sees_the_full_record_of_its_patients_and_nothing_else` |
| R1 | Grants per role, matching a written matrix cell by cell | [access-control.md](access-control.md); `tests/test_access.py::test_each_role_reads_exactly_its_cell_of_the_matrix` |
| R2 | Keyed pseudonyms, key outside the database and its tools | [transform/pseudonyms.py](../transform/pseudonyms.py); `tests/test_marts.py::test_the_key_is_in_no_dbt_file` |
| R2 | No identifier or source key in the marts | `tests/test_marts.py::test_no_identifier_value_appears_in_any_mart`; `tests/test_marts.py::test_no_mart_has_an_identifier_or_a_source_key_column` |
| R3 | Small-cell suppression (k = 10), no totals | [dbt/macros/suppress.sql](../dbt/macros/suppress.sql); `tests/test_access.py::test_every_count_below_k_is_suppressed_in_the_public_layer` |
| R3 | Suppression in what the repository publishes too | `tests/test_marts.py::test_the_committed_results_have_no_small_patient_count` |
| R4 | Re-linking by the steward only, logged, log unchangeable | [security/roles.sql](../security/roles.sql); `tests/test_access.py::test_a_relink_returns_the_identity_and_adds_a_log_row`; `tests/test_access.py::test_the_steward_cannot_change_or_delete_the_log` |
| R5 | The public app holds only a read-only public login and builds no identifiable screen | `tests/test_app.py::test_hosted_mode_has_no_role_switcher_and_no_timeline`; `tests/test_hosted.py::test_the_hosted_login_has_no_power_beyond_logging_in` |
| R5 | Only `marts_public` is published, and nothing else may be on the host | [publish/publish.py](../publish/publish.py); `tests/test_access.py::test_publishing_refuses_a_target_that_holds_anything_else` |
| R6 | Secrets in gitignored files only; secret scan on every push | `tests/test_repo_hygiene.py::test_secrets_and_data_are_ignored`; [.github/workflows/ci.yml](../.github/workflows/ci.yml) |
| R7 | Constraints, manifest-checked loads, data-quality checks | `tests/test_database.py::test_a_bad_row_is_refused`; `tests/test_marts.py::test_question_7_finds_no_data_quality_problems` |
| R7 | The model is labelled not for care, everywhere it appears | [governance/model-card.md](model-card.md); [app/public_views.py](../app/public_views.py) |

## Residual risk and what remains open

- **Spoofing** (someone poses as a clinician): out of scope here, no real authentication ([threat-model.md](threat-model.md)).
- **Retention, data subject rights, breach procedure, processor contract (Art. 28) with the hosting provider:** not covered; required before real data.
- **The owner account** is not limited by the roles ([access-control.md](access-control.md), "Known limits").
- **Consultation:** with real data, the data protection officer's advice is sought and recorded (Art. 35(2)), and the supervisory authority is consulted if high risk remains (Art. 36). *Not done: there is no officer for a fake dataset.*
