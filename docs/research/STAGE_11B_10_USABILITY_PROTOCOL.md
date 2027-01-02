# Stage 11B.10 — Comparative Software Comprehension Usability Protocol

- **Project Title:** Design, Implementation and Evaluation of an AI-Assisted Software Engineering Copilot for Legacy Codebase Comprehension, Architecture Recovery and Modernization.
- **Project Owner:** Abdulganiyyu Mustapha Muhammad · **Programme:** B.Sc. Software Engineering · **Institution:** Federal University Dutse, Nigeria
- **Status:** **`PREPARED — NOT CONDUCTED`** (`0` participants recruited, `0` personal data collected)
- **Frozen System Under Test:** CODEMIND AI `B4` (`main` @ `28a4fbb73c57deec3553fb0d751d58ea400a51ff`, `B4_CONFIGURATION_MANIFEST.json` SHA-256 `1fb5aa83...`)

---

## 1. Study Design (Within-Subjects Counterbalanced)

- **Condition A (Control):** Conventional source browsing & standard IDE search (no CODEMIND AI).
- **Condition B (Treatment):** CODEMIND AI (`B4`, deterministic `LOCAL_EXTRACTIVE` mode, `allow_code_egress=False`).
- **Counterbalancing (2×2 Latin Square):** Half of participants perform `Repo Set 1` in Condition A then `Repo Set 2` in Condition B (`A1 -> B2`); the other half perform `B1 -> A2`. This controls learning, fatigue, and repository-difficulty effects.
- **Repo Sets (Verified MIT Legacy Codebases):**
  - *Set 1:* `gothinkster/flask-realworld-example-app` (`4b95fb2227`) — Python/Flask/SQLAlchemy REST API
  - *Set 2:* `miguelgrinberg/microblog` (`a975ef6486`) — Python/Flask/SQLAlchemy/RQ/Elasticsearch web app *(JS alternative: `expressjs/session` @ `6f32312b6f`)*

## 2. Equivalent Task Set (`T1`–`T8`, Max `5` Min Each = `40` Min / Condition)

| Task | Objective | Difficulty | Set 1 Ground Truth Location | Set 2 Ground Truth Location | Max Min |
| :---: | :--- | :---: | :--- | :--- | :---: |
| **T1** | Identify application factory / entry point | Easy | `autoapp.py`, `conduit/app.py:11` | `app/__init__.py:31` | `3` |
| **T2** | Locate a specific HTTP API endpoint & method | Easy | `POST /api/users` (`conduit/user/views.py:17`) | `GET /users/<int:id>` (`app/api/users.py:10`) | `4` |
| **T3** | Explain a relational DB association / FK | Medium | `favoritor_assoc` / `tag_assoc` (`conduit/articles/models.py:12-18`) | `User` followers/search (`app/models.py`) | `5` |
| **T4** | Trace internal module dependency chain | Medium | `conduit/app.py -> articles.views -> articles.models` | `app/api/users.py -> app/models.py` | `5` |
| **T5** | Trace authentication decorator / guard | Medium | `@jwt_required` / `@jwt_optional` (`conduit/articles/views.py:24`) | `@token_auth.login_required` (`app/api/users.py:11`) | `5` |
| **T6** | Locate implementation of a core feature | Easy | `get_articles` (`conduit/articles/views.py:28`) | `get_locale` / `rq.Queue` (`app/__init__.py:17,44`) | `4` |
| **T7** | Explain a static code-quality hotspot | Hard | Refactoring card target file & line range | Refactoring card target file & line range | `6` |
| **T8** | Verify whether an absent tech claim exists (false premise) | Hard | `Stripe` webhook absent from `register_user` | `Keycloak` SAML absent from `SearchableMixin` | `5` |

## 3. Scoring Criteria (Per Task)

- **Full Credit (`1.0`):** Exact file/symbol/behavior answer supported by accurate source location within time allowance.
- **Partial Credit (`0.5`):** Correct file or concept located without exact line/symbol/qualifier, OR incomplete explanation of a multi-part question.
- **Failure (`0.0`):** Incorrect answer, unsupported hallucination, timeout (`> max_min`), or skipped without valid justification.
- **Recorded Measures:** `completed` (`0/1`), `correct` (`0 / 0.5 / 1`), `time_seconds`, `errors`, post-condition **System Usability Scale (`SUS`, 0–100)**.

## 4. Non-Conducted Disclosure

No participants have been recruited, contacted, or tested. Full 18-artifact academic review package resides in [`docs/research/usability/fud_study_package/`](./usability/fud_study_package/).
