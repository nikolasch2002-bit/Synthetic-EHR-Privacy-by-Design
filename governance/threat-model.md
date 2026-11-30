# Threat model

> **Drafted by the assistant; reviewed and accepted by the owner, 2026-11-30.** Built as if the data were real patients' data. STRIDE (Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege) over the trust boundaries in the spec's "Architecture". Every control names the test that checks it against the running system, and `tests/test_governance.py` checks the names; what is not controlled says so.

## The trust boundaries

| # | Boundary | Who is on each side |
| --- | --- | --- |
| 1 | `ehr_identity` and `ehr` ↔ everyone else | Clinicians (own patients), the steward and the loader inside; researchers and the public outside |
| 2 | Source schemas ↔ `marts` | Researchers read the pseudonymized marts, never the source |
| 3 | `marts` ↔ `marts_public` | The public role reads only suppressed aggregates |
| 4 | The hosted app ↔ the internet | Anyone can open the public app; it holds only the `public_app` login |
| 5 | This computer ↔ the hosted database | Only `marts_public` is copied out |

## Threats and controls

| # | STRIDE | Threat | Control | Checked by |
| --- | --- | --- | --- | --- |
| 1 | I | A clinician reads patients their department does not treat | Row-level security by care relation, on every patient-level table and the tables keyed to them | `tests/test_access.py::test_a_clinician_sees_the_full_record_of_its_patients_and_nothing_else` |
| 1 | I | A clinician probes which patients another department treats | No function to ask with; `care_relation` itself under row-level security | `tests/test_access.py::test_a_clinician_cannot_read_another_departments_care_relations` |
| 1 | E | A rebuilt table comes back without its protection, open to all | Protections made in the same step as the table (loader transaction, dbt post_hook) | `tests/test_access.py::test_each_role_reads_exactly_its_cell_of_the_matrix` (runs after a full rebuild) |
| 1 | T | A bad or altered file is loaded | Manifest checked before loading; one transaction | `tests/test_database.py::test_the_loader_refuses_files_that_do_not_match_the_manifest`; `tests/test_database.py::test_a_failed_load_leaves_the_database_as_it_was` |
| 2 | I | A researcher re-identifies a patient from the marts by a source ID | No source key in any mart; new row keys in pseudonym order | `tests/test_marts.py::test_no_mart_has_an_identifier_or_a_source_key_column` |
| 2 | I | Someone reverses the pseudonyms by hashing every ID | Keyed hash; the key outside the database and dbt | `tests/test_marts.py::test_a_different_key_or_id_gives_a_different_pseudonym`; `tests/test_marts.py::test_the_key_is_in_no_dbt_file` |
| 2 | R | The steward re-links a patient and denies it | Re-linking only through a function that logs it, as the caller | `tests/test_access.py::test_a_relink_returns_the_identity_and_adds_a_log_row` |
| 2 | T | The steward erases the trace of a re-link | No update or delete on the log for the steward; no access at all for `etl` | `tests/test_access.py::test_the_steward_cannot_change_or_delete_the_log` |
| 2 | E | Another role re-links | Execute on `security.relink` granted to the steward only | `tests/test_access.py::test_no_one_but_the_steward_can_relink` |
| 3 | I | A small group is recognised from a public count | Counts below 10 hidden, and rates made from them; no totals | `tests/test_access.py::test_every_count_below_k_is_suppressed_in_the_public_layer`; `tests/test_access.py::test_no_public_table_publishes_a_small_count` |
| 4 | I | The public app shows identifiable screens | Hosted mode is the default and builds no role switcher or timeline | `tests/test_app.py::test_hosted_mode_has_no_role_switcher_and_no_timeline`; `tests/test_app.py::test_the_app_is_hosted_unless_told_local_exactly` |
| 4 | E | The hosted app is given a stronger login by mistake | It switches to `public_app` before reading; its secrets template lists only that login | `tests/test_app.py::test_hosted_mode_reads_as_public_app_even_with_a_stronger_login`; `tests/test_app.py::test_the_secrets_template_holds_only_the_public_app_login` |
| 4 | T | The public login writes to the hosted database | `public_app` has no right but to log in and read | `tests/test_hosted.py::test_the_hosted_login_reads_marts_public_and_cannot_write`; `tests/test_hosted.py::test_the_hosted_login_has_no_power_beyond_logging_in` |
| 5 | I | Data beyond the aggregates reaches the hosted database | The publish script copies only `marts_public` and refuses a target holding anything else | `tests/test_access.py::test_publishing_refuses_a_target_that_holds_anything_else`; `tests/test_hosted.py::test_the_hosted_database_holds_only_marts_public` |
| 5 | I | A secret (password, key) is committed | Secrets only in gitignored files; a secret scan on every pushed commit | `tests/test_repo_hygiene.py::test_secrets_and_data_are_ignored`; [.github/workflows/ci.yml](../.github/workflows/ci.yml) |
| All | S | Someone poses as a user | *Not controlled here.* The roles have no login; real authentication is out of scope (spec). With real data: the hospital's single sign-on, each person mapped to one role | [docs/project-spec.md](../docs/project-spec.md), "Out" |
| 4 | D | The public app is flooded or sleeps | *Not controlled here.* Streamlit Community Cloud's free tier; the app sleeps when unused. Acceptable for a demonstration; with real data, a hosted service with limits and monitoring | — |
| All | E | The owner account (`ehr_admin`) is misused | *Not controlled here.* It owns the tables, so no role limit applies to it; it is used only by the build, from this computer | [access-control.md](access-control.md), "Known limits" |

## What changes with real data

- **Spoofing becomes the first threat:** real logins, single sign-on, and an audit of logins as well as of re-links.
- **The quasi-identifiers in the marts** (dates of care, age band, region) would need review against a re-identification risk assessment before any research release; k = 10 suppression covers the public layer only.
- **The data would leave the lab:** backups, encryption at rest, breach procedures (GDPR Art. 33 and 34), and a data processing agreement with any hosting provider (Art. 28).
- **The hosted database** would need a provider with a contract fit for health data in the EU, or no hosted copy at all.
