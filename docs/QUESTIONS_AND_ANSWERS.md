# Questions and Answers

A running log of questions, clarified wording when useful, and answers.

For each question, the entry will include:
- **Question as asked** — preserving the original wording.
- **Clarified question** — a cleaner version when clarification helps.
- **Answer** — the response.

---

## 1. AST: what it is and what it does

**Question as asked:** “what is ast ?what is the role of ast ?”

**Clarified question:** What is an Abstract Syntax Tree (AST), and what role does it play in this backend?

**Answer:**

An **AST (Abstract Syntax Tree)** is a tree-shaped representation of source code. A parser reads the code and organizes it by its programming-language structure—such as functions, parameters, loops, conditions, and expressions—rather than treating it as one long string of characters.

For example, in `if (n > 0) return n;`, the parser can represent an `if` statement with a condition (`n > 0`) and a `return` statement inside it. That structure makes it possible to ask reliable questions like “Does this function contain a loop?” without relying only on fragile text searches.

In this project, Tree-sitter builds the C++ syntax tree. The backend uses it to:

- Check whether submitted code parses as C++ and help locate syntax errors.
- Collect structural facts such as functions, recursion, loops, and nesting.
- Split larger files into function- or syntax-sized chunks before model inference.
- Check some generated comment claims against the actual syntax—for example, rejecting a claim that a statement is a loop when it is not.
- Evaluate quiz rules such as `recursion`, `no_loops`, `array`, and `vector`.
- Extract function signatures and parameters for optimization checks.

The AST provides **structural facts**, not a complete understanding of what a program is intended to do. It does not execute the program, prove that an optimization is correct for every input, or guarantee that an AI-generated explanation is true. In this backend, it complements the model by grounding checks in the code’s parsed structure.

---

## 2. How duplicate code is detected

**Question as asked:** “how it detect duplicates code ?”

**Clarified question:** How does this backend detect duplicate C++ code, including duplicates in quiz submissions?

**Answer:**

The backend uses `app/services/deduplication_service.py` for both the `/deduplicate` endpoint and quiz-report duplicate matching.

When Tree-sitter is available, the service:

1. Parses each C++ file and visits each function definition.
2. Walks the function's AST and serializes its syntax into a normalized token signature.
3. Ignores comments and replaces identifiers, in order of appearance, with generic names such as `id_0`, `id_1`, and so on. This lets functions with the same structure but renamed variables or function identifiers match.
4. Keeps the first signature it sees. If the same normalized signature appears again, it reports the later function as a duplicate of the first, including file and line information.

Formatting and comments do not affect this AST signature, but operators, keywords, and literal values remain part of it. This is an exact normalized-structure comparison, not a fuzzy or semantic comparison: it can miss code that implements the same idea with a different structure, and common identical functions can be flagged even when copied independently.

For quizzes, the service compares the **latest submission** from each student when a teacher opens the quiz report. It adds matching student names to each affected report row; it does not block submission or assign a plagiarism score. The test `tests/test_quiz.py::test_quiz_no_resubmit_and_duplicate_detection` covers a matching pair whose variables were renamed.

If Tree-sitter is unavailable, the service falls back to matching normalized brace-delimited blocks. That fallback removes `//` line comments and collapses whitespace, but it does not alpha-rename identifiers or strip block comments, so renamed-variable copies may not match. The result is best-effort duplicate evidence, not proof of plagiarism.

---

## 3. What each API does

**Question as asked:** “explainme the role of each api ?”

**Clarified question:** What API endpoints does this backend provide, what does each one do, and which ones require authentication?

**Answer:**

A **route** is one API operation, identified by an HTTP method and a URL. `GET` usually reads information; `POST` usually submits data or performs an action; `DELETE` removes something. In the table below, **Bearer required** means send `Authorization: Bearer <token>` from `/auth/register` or `/auth/login`.

### System and C++ tools

| Method and route | Auth? | Role |
| --- | --- | --- |
| `GET /` | No | Serves the browser playground page. |
| `GET /health` | No | Cheap liveness check: is the API process running? |
| `GET /ready` | No | For the GGUF backend, checks the configured model file and llama-server; for CodeT5 it reports the in-process backend. Also reports compiler availability, which does not gate readiness. |
| `POST /validate-code` | No | Checks whether submitted text parses as C++; may return a syntax-fix suggestion for preview. No model call or history write. |
| `POST /analyze` | Optional | Reviews C++ and returns commented code, an explanation, review signals, and per-function results. A valid bearer token can save the request to the user's history on a cache miss; a cache hit skips the history write. |
| `POST /optimize` | Yes | Requests an optimization/rewrite, then checks the candidate where possible. See `changed`, `verified`, and `note`; generated tests are not proof for all inputs. |
| `POST /defects` | No | Reports deterministic compiler, optional cppcheck, and syntax-tree findings. `run_code: true` additionally executes submitted code without a security sandbox. |
| `POST /deduplicate` | No | Finds duplicate functions/code blocks among submitted files and returns the files with detected duplicates removed. |
| `GET /users/top` | No | Returns a leaderboard; `sort_by` can be `total`, `analyze`, or `optimize`, with a bounded `limit`. |

### Accounts and analysis history

| Method and route | Auth? | Role |
| --- | --- | --- |
| `POST /auth/register` | No | Creates an account and returns a session token. |
| `POST /auth/login` | No | Checks credentials and returns a session token. |
| `GET /auth/me` | Yes | Returns the signed-in user's profile. |
| `POST /auth/logout` | Yes | Revokes the current session token. |
| `GET /analyze/history` | Yes | Lists the caller's saved analysis/optimization history with pagination. |
| `GET /analyze/history/{entry_id}` | Yes | Returns one history entry belonging to the caller. |

### Code sharing

All `/shares` routes require a bearer token.

| Method and route | Role |
| --- | --- |
| `POST /shares` | Sends a code share to another account. |
| `GET /shares/recipients?q=...` | Lists searchable recipient accounts (names, not email addresses). |
| `GET /shares/stats` | Shows counts and counterpart lists for sent/received shares. |
| `GET /shares/inbox` | Lists shares received by the caller. |
| `GET /shares/sent` | Lists shares sent by the caller. |
| `POST /shares/{share_id}/read` | Marks a received share as read; recipient only. |
| `POST /shares/{share_id}/return` | Updates a share in place and records an update-history entry; either participant can update it while their copy exists. |
| `GET /shares/{share_id}/history` | Lists updates to a share; sender or recipient only. |
| `DELETE /shares/{share_id}` | Hides/deletes the share for the caller's side; it is fully removed after both sides delete it. |

### Coding quizzes

All `/quizzes` routes require a bearer token.

| Method and route | Role |
| --- | --- |
| `POST /quizzes` | Creates a teacher's quiz and assigns it to student IDs. |
| `GET /quizzes/created` | Lists quizzes created by the caller. |
| `GET /quizzes/assigned` | Lists quizzes assigned to the caller. |
| `GET /quizzes/{quiz_id}` | Returns quiz details and the caller's own submission, if any. |
| `POST /quizzes/{quiz_id}/submit` | Compile-checks a submission, applies the required AST rules, stores the latest result, and records an attempt. It does not execute the compiled student program. A compiler must be installed; currently, a missing compiler can be mistaken for a successful compile check. |
| `GET /quizzes/{quiz_id}/report` | Teacher-only report with each student's latest submission and report-time duplicate matches. |
| `GET /quizzes/{quiz_id}/report/{student_id}/history` | Teacher-only list of that student's recorded attempts, newest first. |

The built-in Swagger UI at `http://localhost:8000/docs` lists the request and response schemas and lets you try routes. One current mismatch: `/optimize` requires a bearer token, but the browser playground does not currently send one, so its Optimize button fails authentication. Also, do not enable `/defects`'s `run_code` option for untrusted callers without adding isolation.
