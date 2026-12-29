# Context brief for a new AI session

Paste the block below when starting a session scoped to this backend. It covers
what a fresh session would otherwise spend its first ten tool calls
rediscovering, and the handful of decisions that look wrong until you know why
they were made.

Keep it updated when those decisions change — a stale brief is worse than none,
because it is believed.

---

```
I'm working on a FastAPI backend that serves an AI C++ code-review model to a
mobile app. Project root: /Volumes/Data/saffi/fyp_backend

WHAT IT DOES
POST /analyze takes C++ and returns commented code, an explanation, review signals,
and per-function results. Tree-sitter static analysis is computed internally but
is not returned as a standalone response field. POST /optimize proposes a rewrite
and checks it against generated inputs when possible. Auth, history, sharing,
quizzes, and Roman Urdu translation are also part of the backend. The Android app
is a main client, so response contracts matter. Quiz submissions keep the latest
result plus per-attempt history; the teacher report computes duplicate matches
from latest submissions. See `docs/QUIZZES.md` and `docs/API.md`.

THE MODEL
Recently switched from a fine-tuned CodeT5 to a fine-tuned Qwen2.5-Coder-1.5B
(QLoRA), merged and quantised to GGUF, served by llama.cpp. MODEL_BACKEND in
.env picks the engine: "cpp_reviewer_gguf" (current; "qwen_gguf" and
"llm_gguf" are aliases) or "codet5" (legacy, in-process). The GGUF path talks
to llama-server over HTTP on port 8081; the API defaults to port 8000 (`PORT`
can override it).

Roman Urdu now also uses a backend-local model:
models/roman-model/t5-stage2-c. translation_service loads it lazily when
output_language=roman_urdu; if it is missing or errors, the older frame
translator is used. Placeholders are still masked/restored and unsafe
translations fall back to English.

For /analyze, output_language defaults to english. With roman_urdu, the main
explanation is Roman Urdu and commented_code is rebuilt from the user's
original C++ with Roman Urdu comments appended. The route's response filter
currently returns input_code, commented_code, explanation, needs_review,
review_reasons and functions. Other internal fields such as static analysis,
line comments and anchor stats are computed but not exposed by that filter.
Time and space complexity are stripped from the public explanation.

  ./run_model_server.sh --bg    # llama.cpp, loads models/gguf/*.gguf
  ./runserver.sh                # the API
  curl localhost:8000/ready     # says what is missing if anything is

THE DESIGN DECISION THAT EXPLAINS MOST OF THE CODE
The model returns comments as {line, code, comment} records rather than a
rewritten copy of the source. Each record quotes the line it describes, so it
can be checked against the submission and dropped when it refers to a line the
user never wrote. commented_code is then the user's own source with comments
appended - never a model reconstruction of it.

This matters because the model's line NUMBERS are unreliable (~25% correct)
while its QUOTES are not (~100%), so anchors are relocated by their quoted text
before use. Measured on a real 138-line file: 42 comments proposed, 39 kept, 3
hallucinations dropped, 29 line numbers silently corrected.

Known limitation: this proves a comment is attached to a line that exists and is
quoted correctly. It does NOT prove the comment is true of that line. Roughly
10% of comments on real code are still factually wrong.

Part of that gap is now closed, and the closure is measured. Three rules
discard comments that are provably untrue of their line: one on lines carrying
only punctuation (a brace has nothing to be about, and the model fills the gap
with invention), one on comments citing numbers their line does not contain,
and one AST stage that rejects claims of iteration or recursion the syntax tree
refutes plus names cited as code that the enclosing function never mentions.
Against 46 hand-labelled comments (scripts/comment_validator_fixture.json,
replayed by scripts/eval_comment_validator.py): 5 wrong, 3 rejected, 0 correct
comments lost - precision 1.00, recall 0.60. What remains uncaught is the class
that needs real semantics, e.g. "move the larger element to the front" on a
line that moves the smaller one. anchor_stats reports every rejection.

46 comments over two programs is enough to tune precision and to demonstrate
the method. It is not enough for a tight interval on the error rate.

OTHER THINGS THAT LOOK ODD BUT ARE DELIBERATE
- Files are split on syntax boundaries before being sent. The checkpoint was
  trained on ~15-line functions; a whole file neither fits its context nor
  matches anything it has seen. Chunks are line ranges so the mapping back to
  file coordinates is exact.
- /optimize compiles the original and candidate and compares generated test
  inputs when it can. A structural fallback may allow a candidate when execution
  comparison is unavailable; then `verified` is false. If checks reject the
  candidate or cannot examine it, the original is returned. This is not a proof
  for every input or a security sandbox.
- ~150 lines of anchoring/chunking are duplicated from the training repo rather
  than imported: this project pins transformers 4.46 / torch 2.0.1 and that one
  needs 4.57, and this backend must stay independently deployable.
- /health is a cheap liveness probe the load balancer polls. /ready is the one
  that talks to the model server. Do not merge them.
- torch and transformers (~2 GB) are only needed by the legacy CodeT5 path and
  by the in-process Roman Urdu T5. Both import them inside the functions that
  use them, so they are an optional extra: `uv sync --extra codet5`. A missing
  install surfaces as the RuntimeError the router renders as a 503, not as an
  ImportError at startup.

CONSTRAINTS
- Python 3.11 and numpy<2 are both torch 2.0.1's constraints, and apply only
  when the `codet5` extra is installed
- ruff with ANN rules: type annotations are enforced, line length 100
- mypy strict
- Run tests with `.venv/bin/python -m pytest -q`; model-backed tests need
  `llama-server` and the model running, while compiler-dependent tests may skip.
- models/ is gitignored; the 940 MB GGUF is shared out of band
- The /analyze public response is filtered in `app/routers/analyze.py` to
  input_code, commented_code, explanation, needs_review, review_reasons and
  functions. Keep internal/debug fields out unless the Android client contract
  changes. The public explanation should not include time or space complexity.

The training repo is a separate project at /Volumes/Data/fyp8th_clean (dataset
building, QLoRA training, evaluation, GGUF conversion). Only touch it if the
work is about training or the model itself.

Please read docs/SETUP.md and docs/API.md before changing anything.
```

---

## Keeping the two projects apart

| Work | Project |
| --- | --- |
| endpoints, schemas, auth, history, serving | `fyp_backend` (this one) |
| dataset, training, evaluation, GGUF builds | `fyp8th_clean` |

The split is worth preserving in sessions too. A session that holds both ends up
proposing training changes to fix serving bugs, and serving changes to fix
training ones.

## What to add when you start a session

Say what you actually want. The brief above says what the project is; it does
not say what today's task is, and a session given only background tends to
start refactoring.
