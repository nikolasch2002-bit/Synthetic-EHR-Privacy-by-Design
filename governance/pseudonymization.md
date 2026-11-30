# Pseudonymization

> **Drafted by the assistant; reviewed and accepted by the owner, 2026-11-30.** Built as if the data were real patients' data. Every claim names the code or test that backs it, and `tests/test_governance.py` checks that each named test exists.

## What is replaced, and with what

| Identifier in the source | In the marts | Where |
| --- | --- | --- |
| Internal `patient_id` | A keyed pseudonym, `SYN-P-` and 16 hex characters | [transform/pseudonyms.py](../transform/pseudonyms.py) |
| Name, MRN, street, postcode, city | Not carried over at all | [dbt/models/marts/dim_patient.sql](../dbt/models/marts/dim_patient.sql) |
| Exact birth date | Age band (10 years), from the birth year only | same |
| Address | Province, as a region | same |
| `encounter_id`, `lab_order_id`, `condition_id` (they encode the patient ID) | New row keys, numbered in pseudonym order | [dbt/models/staging/stg_encounter_key.sql](../dbt/models/staging/stg_encounter_key.sql) |

Proofs: `tests/test_marts.py::test_no_mart_has_an_identifier_or_a_source_key_column` and `tests/test_marts.py::test_no_identifier_value_appears_in_any_mart`.

## The pseudonym: HMAC-SHA-256 with a secret key

`pseudonym = "SYN-P-" + first 16 hex characters of HMAC-SHA-256(key, "patient:" + patient_id)`.

- **Same patient and key, same pseudonym**, so the marts join across tables and across rebuilds: `tests/test_marts.py::test_same_id_and_key_give_the_same_pseudonym`.
- **A different key or patient, a different pseudonym**: `tests/test_marts.py::test_a_different_key_or_id_gives_a_different_pseudonym`.
- 16 hex characters are 64 bits: a collision among 40,000 patients has a chance of about 1 in 23 billion, and the link table's unique constraint would refuse one anyway ([transform/pseudonyms.py](../transform/pseudonyms.py)).
- `"patient:"` in front of the ID separates this use of the key from any other it might get later.

## Why a plain hash is not enough

Patient IDs are small whole numbers (1 to 40,000). Anyone could hash every number from 1 to a million in seconds and build a table back from hash to ID: a plain hash of an ID only looks secret. With a secret key, the same table cannot be built without the key, so re-linking needs the key, and so needs the steward. This is what GDPR Art. 4(5) asks of pseudonymisation: the additional information needed to re-attribute the data is "kept separately" and protected.

## Where the key is, and where it is not

- **In `.env` only** (`PSEUDONYM_KEY`, 64 hex characters), gitignored, and denied to the assistant; created by a script and never printed. In CI, a fresh random key for every run ([.github/workflows/ci.yml](../.github/workflows/ci.yml)).
- **Not in the database.** The pseudonym is computed in Python, and only the link, `patient_id → pseudonym`, is written to `ehr_link.patient_pseudonym`. Computing it in SQL would put the key in the SQL text.
- **Not in dbt's files.** dbt never receives the key, so it cannot reach its compiled SQL or logs (a leak an earlier project had: [docs/lessons-learned.md](../docs/lessons-learned.md)). Proof: `tests/test_marts.py::test_the_key_is_in_no_dbt_file`.

## Who can re-link, and how

Only `data_steward`, with `security.relink(pseudonym)` ([security/roles.sql](../security/roles.sql)). Every call writes a row to `security.relink_log` (when, which role, which pseudonym), which the steward can read but never change or delete, and `etl` cannot read at all.

Proofs: `tests/test_access.py::test_a_relink_returns_the_identity_and_adds_a_log_row`, `tests/test_access.py::test_the_steward_cannot_change_or_delete_the_log`, `tests/test_access.py::test_no_one_but_the_steward_can_relink`. Full matrix: [access-control.md](access-control.md).

## Rotating the key

When the key may have leaked, or on a schedule:

1. Make a new key and replace `PSEUDONYM_KEY` in `.env`: `python -c "import secrets; print(secrets.token_hex(32))"`.
2. Rebuild: `python -m transform`, then `python -m ml`. Every pseudonym changes; nothing else in the marts does: `tests/test_marts.py::test_a_new_key_changes_every_pseudonym_and_nothing_else`.
3. Note the date and the reason in a rotation log, kept with the key, not in the repository.

**What rotation breaks, on purpose:** any pseudonym copied out before (an export, a researcher's notes, a row in `security.relink_log`) can no longer be linked to the new marts, and can be re-linked only with the old key. With real data, the old key would be destroyed, or archived under the steward's control for as long as the audit log must be answerable.

**Also changed by a rotation: the model's train/test split.** The split by patient is drawn over the pseudonyms (the model never sees the internal ID), so a new key puts different patients in the test set, and the test-set numbers move. The planted effects are still recovered; the metrics are not comparable across rotations.

### Rotation log

| Date | Why | What happened |
| --- | --- | --- |
| 2026-11-30 | First rotation on purpose, to practise it (docs/lessons-learned.md) | New key in `.env`, old key destroyed (the data is fake). All 40,000 pseudonyms changed, none stayed the same; the marts' row counts and every `marts_public` table were identical before and after, so the hosted database needed no republish. The model's split was redrawn: test AUROC 0.766 → 0.723 (rule score 0.735 → 0.675), test events 44 → 51; all 11 planted effects still recovered. The date and reason are also noted in `.env`, beside the key |

## What pseudonymization does not do

- **The marts are still personal data.** Pseudonymised data stays personal data under the GDPR (Recital 26), because the steward can re-link it. So the marts are protected too: only `researcher` and `data_steward` read them.
- **Quasi-identifiers remain:** dates of visits and tests, age band, sex, region, conditions. Someone who knows enough about one person's care could recognise them in the marts. That is why only `marts_public` (aggregates, counts below 10 suppressed) is public: [access-control.md](access-control.md), "Small-cell suppression".
- **The key protects against outsiders, not against the steward**, who can re-link by design; the audit log is what makes that visible.
