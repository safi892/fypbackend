## Code Analyzer Backend

FastAPI backend for C++ code review, static analysis, automated commenting, and checked recursion-to-loop optimization powered by a fine-tuned local LLM and Tree-sitter. Optimization checks use finite generated inputs; see the `verified` response field and `docs/PROJECT_WALKTHROUGH.md` for their limits.

---

### Browser Playground

Start the model and API server, then open **http://localhost:8000/**:

```bash
export LLAMA_MODEL_PATH=models/gguf/cpp-review-v3-q4_k_m.gguf
./run_model_server.sh --bg
./runserver.sh start
```

Or run uvicorn directly with hot reload:

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

On Windows, open Command Prompt in the project directory and run:

```bat
setup.bat
```

---

### How to Test the APIs

You can test the backend using four methods:

#### 1. Web Playground UI (`http://localhost:8000/`)
- Paste any C++ function or complete program (or click **Example**).
- Real-time syntax checking verifies C++ syntax as you type (`POST /validate-code`).
- Choose **English** or **Roman Urdu**.
- Use **Convert recursion to loop** to request an iterative rewrite (see the current authentication limitation below).
- Click **Analyze code** (or press <kbd>Ctrl/Cmd</kbd> + <kbd>Enter</kbd>).
- View the unified response card containing:
  - **Function-level Docstrings** (`Function`, `Summary`, `Inputs`, `Process`, `Returns`).
  - **Inline comments** explaining statements.
  - **Code explanation** and review diagnostics.

**Current limitation:** the playground's Optimize button calls `/optimize` without a bearer token, but the current backend handler requires one. Analysis works without login; browser optimization currently fails until the UI sends a token or the handler's auth behavior is changed.

#### 2. Interactive OpenAPI / Swagger UI (`http://localhost:8000/docs`)
- Test all endpoints with live interactive requests and schema inspection.
- ReDoc alternative available at **http://localhost:8000/redoc**.

#### 3. Command Line (`curl`)

```bash
# Health probe
curl http://localhost:8000/health

# Readiness probe (compiler, llama-server, model)
curl http://localhost:8000/ready

# Fast syntax check
curl -X POST http://localhost:8000/validate-code \
  -H "Content-Type: application/json" \
  -d '{"code": "int add(int a, int b) { return a + b; }"}'

# Code analysis with function doc comments & line annotations
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"code": "int f(int a[], int n) {\n    int x = a[0];\n    for (int i = 1; i < n; i++) if (a[i] > x) x = a[i];\n    return x;\n}"}'

# Recursion-to-loop conversion (requires a token from /auth/login or /auth/register)
curl -X POST http://localhost:8000/optimize \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <session-token>" \
  -d '{"code": "int sum(int n) { if (n <= 0) return 0; return n + sum(n - 1); }", "mode": "iterate", "source": "web"}'
```

#### 4. Programmatic Client Integration
See complete client integration examples (JavaScript, Python, Dart/Flutter) in the [API Reference](docs/API.md).

---

### Key Capabilities

- **Structured Function Docstrings**: Automatically prepends Javadoc/Doxygen block comments above every function:
  ```cpp
  /**
   * Function: f
   * Summary: Finds the maximum element.
   * Inputs: int a[], int n
   * Process: Iterates through elements in a loop, applying conditional updates.
   * Returns: int
   */
  ```
- **Quote-Anchored Comment Attachment**: The model quotes source lines; the backend relocates those anchors against the submitted code and filters unmatched or refuted comments. Correct attachment does not guarantee a comment is semantically true.
- **Checked Optimizations**: Compiles and compares original and proposed code on generated inputs. `verified` reports whether execution checks passed; this is not a proof for every input, and structural-only candidates may be returned with `verified: false`.
- **Multilingual Support**: Supports English and Roman Urdu explanations and comments.
- **Code Sharing with In-Place Updates**: Send code to another account; both sides can update the same share later (`POST /shares/{id}/return`) with a history of every update (`GET /shares/{id}/history`).
- **Coding Quizzes**: Teacher-assigned C++ quizzes with compiler checks, deterministic AST rules, per-student reports, and attempt history (`/quizzes/*`). Quiz submissions compile-check but do not execute the submitted program. See `docs/QUIZZES.md`.

---

### Architecture & Project Contributions (Why this is NOT just an off-the-shelf LLM)

A common misconception when viewing AI-powered projects is assuming the system is a simple wrapper over a general-purpose model. In this project, a raw foundation model alone cannot perform pedagogical C++ review or safe optimization.

#### 1. Why Base Off-The-Shelf Models Fail
1. **Line-Number Hallucination**: Generative models miscount lines ~57%–75% of the time, attaching comments to unrelated statements or empty lines.
2. **Syntactic Hallucinations**: General models frequently place comments on closing braces (`}`, `{`, `};`) or invent non-existent variables and function names.
3. **Semantic Contradictions**: Base models claim a function uses "recursion" or "loops" on code where the Abstract Syntax Tree clearly has neither.
4. **Unverified Optimization**: Generative models produce plausible-looking C++ rewrites that often fail to compile, change program semantics, introduce memory leaks, or degrade performance.
5. **Syntax Destruction in Translation**: Standard machine translation ruins C++ code and variable names when generating Roman Urdu explanations.

#### 2. What We Engineered (The 5 Core Project Innovations)
We designed and built a **Hybrid Neuro-Symbolic C++ Intelligence Architecture**:
1. **Domain-Specific QLoRA Fine-Tuning (`cpp-review-v3`)**:
   - Curated a specialized C++ dataset and trained LoRA adapters across 5 iterations (`v1`–`v5`) to emit structured JSON anchors (`{"line", "code", "comment"}`) bound to statement syntax.
2. **Deterministic Quote-Anchor Relocation Engine (`anchors.py`)**:
   - Uses verbatim source quotes to relocate drifted line numbers and drops quotes that cannot be matched to the submitted code. This checks placement, not whether the generated explanation is true.
3. **AST Semantic Comment Validation Engine (`comment_validation.py`)**:
   - Parses the C++ Abstract Syntax Tree using Tree-sitter to reject comments that claim iteration/recursion or reference variables outside the function's scope.
4. **Differential Optimization Checks (`equivalence.py`, `optimization_service.py`)**:
   - Compiles and runs the original and proposed code on generated inputs using the system C++ compiler (`clang++`/`g++`), compares outputs, and may benchmark runtime. Passing finite tests is evidence, not a proof for all inputs; structural-only fallback results remain `verified: false`. This is not a security sandbox.
5. **AST Token-Masked Roman Urdu Translation Pipeline (`translation_service.py`)**:
   - Custom 61M-parameter T5 translation model with code token masking to preserve C++ keywords and variables.

---

### Documentation

- [Project walkthrough](docs/PROJECT_WALKTHROUGH.md) — Start here for a plain-language explanation of the architecture, request flows, and where to find each behavior in the code.
- [API Reference & Implementation Guide](docs/API.md) — Complete endpoint schemas, request/response models, and client code.
- [Setup & Prerequisites](docs/SETUP.md) — Python 3.11, llama.cpp, models, and compiler setup.
- [Authentication & Database](docs/AUTH.md) — User registration, sessions, and SQLite storage.
- [Optimization research notes](docs/OPTIMIZATION_PIPELINE.md) — Measured experiments plus proposed work; see the walkthrough for the current request flow.
- [Android Integration](docs/ANDROID.md) — Retrofit/OkHttp guide for the mobile app.
- [Coding Quizzes](docs/QUIZZES.md) — teacher quizzes, automated evaluation, per-student reports.


















