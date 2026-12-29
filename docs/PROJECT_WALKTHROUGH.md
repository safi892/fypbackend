# Project walkthrough

This guide explains what the backend does, how a request moves through it, and where to look when you want to understand or change a behavior. It describes the current implementation; use the route handlers and schemas as the final source of truth when older docs differ.

## In one sentence

This is a FastAPI backend for a C++ learning/review app: it parses and checks C++ deterministically, asks a locally hosted fine-tuned model for comments or a rewrite, validates what it can, and persists account-related data in SQLite.

## The moving pieces

```mermaid
flowchart TD
    Client[Browser or Android client] --> API[FastAPI app]
    API --> Parser[Tree-sitter C++ parser]
    API --> Services[Analysis and task services]
    Services --> Model[llama-server on port 8081]
    Model --> Services
    Services --> DB[(SQLite database)]
    API --> Compiler[Local C++ compiler]
```

There are normally two server processes:

- **FastAPI / Uvicorn** serves HTTP endpoints, the browser playground, authentication, and persistence.
- **`llama-server`** loads the large GGUF model once and answers inference requests. FastAPI calls it over HTTP; the normal model path does not load the GGUF into Python.

The compiler is a separate local executable used for optimization comparisons, quiz compile checks, and some diagnostics. Tree-sitter parses C++ into a syntax tree; it does not execute the program. The compiler is optional at API startup, but quiz compile results should not be trusted when it is unavailable (see `docs/QUIZZES.md`).

## How the application starts

`app/main.py` creates the FastAPI application, serves `app/web/` at `/` and `/static`, registers the routers, and initializes the SQLite schema at startup. Configuration is read in `app/core/config.py` from environment variables and, if present, `.env`.

The main route groups are:

| Router | What it handles |
| --- | --- |
| `app/routers/analyze.py` | Syntax validation, analysis, optimization, history, defects, duplicate detection, leaderboard |
| `app/routers/auth.py` | Registration, login, current user, logout |
| `app/routers/share.py` | Sending code, inbox/sent lists, updates, update history |
| `app/routers/quiz.py` | Teacher quizzes, student submissions, reports, attempt history |
| `app/routers/health.py` | Readiness checks for inference/model prerequisites |

Most business logic lives in `app/services/`. Parsing and C++-specific transformations live in `app/parsers/` and `app/model_processing/`. Pydantic request and response shapes live in `app/schemas/`.

## What happens during `POST /analyze`

The handler in `app/routers/analyze.py` coordinates the steps; it is intentionally not one giant model call.

1. **Resolve optional identity.** Analysis can be requested without a token. A valid bearer token makes the request eligible for saved history; an invalid token is rejected.
2. **Check the C++ syntax.** Tree-sitter rejects malformed or non-C++ input before inference.
3. **Look for a cached response.** The SQLite response cache is keyed by endpoint and a hash of the submitted code. A cache hit returns immediately: it skips later analysis work and also skips the normal history/stat write for this request.
4. **Collect static facts.** `app/services/analyzer.py` uses Tree-sitter (with a fallback where available) to inspect functions, loops, recursion, and other structural facts. These are deterministic facts, not model output.
5. **Ask the configured model.** `app/services/model_service.py` selects the backend. Normally it calls `app/services/cpp_review_service.py`, which chunks source at syntax boundaries and sends each chunk to `llama-server`.
6. **Repair and filter comments.** The model returns comment anchors containing a line number, a quote of source code, and a comment. `app/model_processing/anchors.py` relocates anchors using their quoted source, drops quotes that do not match, and renders comments onto the submitted source. AST-based comment validation rejects some claims the syntax contradicts.
7. **Build the response.** Task services prepare comments, explanations, review reasons, function documentation, and optional change information. `needs_review` is a warning signal, not a claim that the remaining output is correct.
8. **Apply optional language/history behavior.** Roman Urdu is requested with `output_language`; `old_code` requests change analysis. On a cache miss, a valid user is recorded in history and the result is cached.

The current `/analyze` router explicitly includes these response fields: `input_code`, `commented_code`, `explanation`, `needs_review`, `review_reasons`, and `functions`. Internal model/debug details are constructed for the pipeline but are not all exposed.

### Why comments are represented as anchors

The model is not trusted to reproduce the whole source file. It proposes records that quote source lines. The backend matches the quote to the submitted code, corrects unreliable line numbers, drops unmatched quotes, and attaches the comments to the user's own text. This protects source text and comment placement.

That is **attachment validation**, not semantic proof: a comment can be attached to the exact right line and still describe it incorrectly. The AST-based rules catch a limited set of contradictions; they do not understand every program's meaning.

### Cache detail to keep in mind

The current response cache lookup uses the endpoint and code text. It does not include options such as `output_language`, `old_code`, `source`, or optimization `mode` in that key. A hit may therefore return a result created with different options, and for `/analyze` it skips the normal history/stat write. If an output seems not to reflect a changed option or a request is missing from history, a cached response may be involved.

## What happens during `POST /optimize`

Optimization is treated as a different promise from review: it changes code, so a plausible-looking rewrite is not enough.

1. `app/services/optimization_service.py` builds or obtains a candidate rewrite.
2. `app/model_processing/equivalence.py` prepares calls for the original and candidate, compiles them with the local C++ compiler, and compares their behavior on generated inputs. It can also measure runtime when the comparison is usable.
3. If execution comparison passes, the candidate is returned with `verified: true`. If comparison is unavailable, the service may return a candidate only when its structural fallback can examine it; that result has `verified: false`. If the candidate fails comparison, or neither check can examine it, the original code is returned. Check `changed`, `verified`, `speedup`, and `note` in the response.
4. The route adds comments, an explanation, and a diff/change summary when possible, then saves optimization history for the authenticated user.

`verified: true` means the implementation's generated checks passed; it is not a mathematical proof for all inputs. A structural-only candidate can have `verified: false`, so clients should not present it as equivalent. Compiler/test execution is not a general-purpose sandbox, so do not expose execution of arbitrary submitted code to untrusted users without isolation.

**Authentication behavior:** the current handler calls `require_user()` before checking `source`, so `/optimize` currently requires a valid bearer token, including when `source` is `web`. The built-in playground currently sends no token, so its Optimize button fails authentication; analysis still works without login. This is stricter than the handler's later `source` branch and some older API documentation.

## Other API features

- **`POST /validate-code`** is a fast syntax-only path. It does not call the model or save history. A suggested fix is a proposal for the client to preview, not an automatically applied edit.
- **`POST /defects`** reports findings from deterministic checks such as compiler diagnostics, cppcheck (when installed), and the parse tree. Its optional `run_code` mode executes the submitted program and is explicitly not sandboxed.
- **`/auth/*`** creates accounts and bearer sessions. Passwords are stored as salted PBKDF2 hashes; session tokens are random values stored in SQLite.
- **`/analyze/history/*`** returns records belonging to the authenticated user.
- **`/shares/*`** stores a code copy addressed to another user. Returning/updating a share changes the shared item and adds an update-history row.
- **`/quizzes/*`** stores teacher assignments and student submissions; submissions are compile-checked and checked against configured AST rules. The report compares current submissions for duplicates, and `GET /quizzes/{quiz_id}/report/{student_id}/history` returns that student's attempt history to the quiz's teacher.

The SQLite schema is created/migrated by `app/core/database.py`. It contains users/sessions, analysis history and response cache, share/update tables, quiz/assignment/current-submission tables, and `quiz_submission_history` snapshots. This project uses SQLite directly rather than an ORM.

## Running it locally

Install the Python dependencies, make the model weights available, and start both processes:

```bash
uv sync
export LLAMA_MODEL_PATH=models/gguf/cpp-review-v3-q4_k_m.gguf
./run_model_server.sh --bg
./runserver.sh start
```

Then check readiness and open the playground:

```bash
curl http://localhost:8000/ready
```

Open `http://localhost:8000/` for the playground and `http://localhost:8000/docs` for Swagger. The API can start without a working model server, but model-backed requests will not be fully available. `/ready` reports which model prerequisites are missing; `/health` only checks that the API process is alive.

See [Setup](SETUP.md) for platform prerequisites and [API Reference](API.md) for request/response examples. Run the tests with:

```bash
.venv/bin/python -m pytest -q
```

Most tests stub model calls. Tests that exercise the real inference path need `llama-server` and the model running; compiler-dependent tests can skip when no C++ compiler is installed.

## A practical reading order

When tracing a behavior, follow this path:

1. Find the endpoint in `app/routers/`.
2. Check its request and response models in `app/schemas/`.
3. Follow the service calls from the router into `app/services/`.
4. For parsing, anchors, syntax, or equivalence, follow imports into `app/parsers/` or `app/model_processing/`.
5. Check persistence in `app/core/database.py` and auth rules in `app/services/auth_service.py`.
6. Look for a focused test in `tests/` before changing behavior.
