# Data protection by design and by default (GDPR Art. 25)

> **Drafted by the assistant; reviewed and accepted by the owner, 2026-11-30.** A legal note: it describes what the law asks and what the system does; it is not legal advice. Article numbers refer to the GDPR (Regulation (EU) 2016/679). Written for the scenario "this system holds real patient data"; the data is in fact entirely fake.

Art. 25(1) asks the controller to build the principles of Art. 5 into the processing itself, "both at the time of the determination of the means for processing and at the time of the processing itself". Art. 25(2) asks that, by default, only the personal data necessary for each purpose is processed and made accessible. Below, each principle, what the system does about it, and where: every row names the code or test that shows it, and `tests/test_governance.py` checks the names.

## Art. 5(1): the principles

| Principle | What the system does | Where |
| --- | --- | --- |
| **(a) Lawfulness, fairness, transparency** | Every column is described with its meaning, personal-data class and readers. Health data (Art. 9) is marked. The public app says on every page that the data is fake and not clinical advice; the model says it learns the generator, not medicine. | [data-dictionary.md](data-dictionary.md); `tests/test_database.py::test_the_dictionary_lists_exactly_the_database_columns_with_their_types`; [app/public_views.py](../app/public_views.py) |
| **(b) Purpose limitation** | Each role exists for one purpose and reads only what it needs: clinicians treat their own patients, researchers analyse pseudonymized data, the public sees suppressed aggregates. The model's predictions stay in the database for researchers. | [access-control.md](access-control.md); `tests/test_access.py::test_each_role_reads_exactly_its_cell_of_the_matrix`; `tests/test_ml.py::test_no_per_patient_prediction_reaches_the_repository` |
| **(c) Data minimisation** | The clinical tables hold the birth year, not the date; the marts hold an age band and a province, not a birth date or address; the hosted database holds only `marts_public`; the hosted app installs and reads only what it shows. | `tests/test_output.py::test_clinical_patient_table_keeps_only_the_birth_year`; `tests/test_marts.py::test_no_mart_has_an_identifier_or_a_source_key_column`; `tests/test_hosted.py::test_the_hosted_database_holds_only_marts_public` |
| **(d) Accuracy** | Constraints refuse impossible rows (a visit ending before it starts, a death before birth); data-quality checks find none in the marts; the loader loads only files that match their manifest. | `tests/test_database.py::test_a_bad_row_is_refused`; `tests/test_marts.py::test_question_7_finds_no_data_quality_problems`; `tests/test_database.py::test_the_loader_refuses_files_that_do_not_match_the_manifest` |
| **(e) Storage limitation** | The dataset is never stored in the repository: it is regenerated from the seed. The hosted database holds aggregates only. *Not implemented:* a retention period and deletion of records past it; with real data, both would be set and tested. | `tests/test_repo_hygiene.py::test_secrets_and_data_are_ignored`; [docs/project-spec.md](../docs/project-spec.md), "Data" |
| **(f) Integrity and confidentiality** | Access enforced inside the database (grants, row-level security); identifiers kept in their own schema; keyed pseudonyms with the key outside the database; small-cell suppression; the database reachable only from the computer itself (127.0.0.1); secrets never committed and scanned for in CI. | [access-control.md](access-control.md); [pseudonymization.md](pseudonymization.md); `tests/test_access.py::test_a_clinician_sees_the_full_record_of_its_patients_and_nothing_else`; `tests/test_access.py::test_every_count_below_k_is_suppressed_in_the_public_layer`; [.github/workflows/ci.yml](../.github/workflows/ci.yml) |

## Art. 5(2): accountability

| What is asked | What the system does | Where |
| --- | --- | --- |
| Being able to show compliance | Every control has a test that runs in CI, and each was shown to fail when the control was removed (recorded in each week's pull request). Re-linking to a person is logged, and the log cannot be changed. Decisions are recorded with their reasons. | `tests/test_access.py::test_a_relink_returns_the_identity_and_adds_a_log_row`; `tests/test_access.py::test_the_steward_cannot_change_or_delete_the_log`; [docs/project-spec.md](../docs/project-spec.md), "Changes to the spec"; [docs/adr/](../docs/adr/) |

## Art. 25(2): by default

| Default | Where |
| --- | --- |
| The app starts in its public mode unless told exactly otherwise, so a misconfigured deployment shows less, never more. | `tests/test_app.py::test_the_app_is_hosted_unless_told_local_exactly` |
| The public app reads as `public_app` even when given a stronger login. | `tests/test_app.py::test_hosted_mode_reads_as_public_app_even_with_a_stronger_login` |
| A role sees nothing it was not granted; the public layer hides every count below 10. | `tests/test_access.py::test_each_role_reads_exactly_its_cell_of_the_matrix`; `tests/test_access.py::test_no_public_table_publishes_a_small_count` |
| No usage statistics are sent to tool makers (dbt, Streamlit). | `tests/test_app.py::test_streamlit_sends_no_usage_statistics`; [dbt/dbt_project.yml](../dbt/dbt_project.yml) |

## Art. 32: security of processing (related)

Art. 32(1)(a) names pseudonymisation and encryption among the measures. Pseudonymisation: [pseudonymization.md](pseudonymization.md). Encryption: the hosted database is reached only over TLS (`sslmode=require`); the local database is reachable only from the computer itself. *Not done:* encryption of the local database's disk, which with real data would be required by the organisation's security policy.
