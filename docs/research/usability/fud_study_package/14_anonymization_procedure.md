# 14 — Anonymization Procedure

1. Assign sequential pseudonyms (`P01`, `P02`, ...) at session check-in.
2. Keep the signed consent form strictly **separate** from task sheets, questionnaires, and CSV data files.
3. Do NOT record names, matriculation numbers, email addresses, or GitHub usernames inside `data/*.csv` or analysis logs.
4. Manually inspect all open-ended questionnaire responses before analysis to strip incidental identifying mentions (names, dates, courses).
5. Publish only participant-level or group-level aggregates (minimum cell size `>= 5` where feasible to prevent re-identification).
