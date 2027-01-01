"""``/analyze`` endpoint — orchestrates the full hybrid review pipeline.

Problem solved: a single request must fan out to static analysis, the shared AI
model, and the per-task services, then combine everything into one response.
This router wires those stages together in order.

Why orchestrate here (not in the services): keeps each service focused on one
task and makes the pipeline order explicit and easy to follow/test.
"""

from fastapi import APIRouter, Depends, Header, HTTPException, Query

from app.core.security import bearer_scheme
from app.model_processing import defect_checks
from app.model_processing.anchors import Anchor, render_commented_code
from app.model_processing.autofix import suggest_quick_fix
from app.model_processing.comment_rules import (
    generate_rule_based_comments,
    has_meaningful_comments,
)
from app.model_processing.statement_comments import detect_suspicious_logic
from app.model_processing.syntax_check import check_cpp_syntax
from app.parsers import cpp_parser
from app.schemas.analyze import (
    AnalyzeRequest,
    AnalyzeResponse,
    AnchorStats,
    ChangeExplanation,
    CodeFixEdit,
    CodeValidationRequest,
    CodeValidationResponse,
    DefectFinding,
    DefectsRequest,
    DefectsResponse,
    DiffRow,
    LineComment,
    OptimizeRequest,
    OptimizeResponse,
    SuggestedFix,
)
from app.schemas.history import (
    HistoryDiffResponse,
    HistoryEntry,
    HistoryListResponse,
    HistoryVersionsResponse,
)
from app.services import (
    change_explanation,
    comment_service,
    diff_service,
    documentation_service,
    explanation_service,
    model_service,
    optimization_service,
    review_service,
    translation_service,
)
from app.services.analyzer import analyze_code as static_analyze
from app.services.auth_service import require_user
from app.services.function_extractor import (
    extract_analysis_functions,
    extract_optimization_functions,
)
from app.services.history_service import (
    diff_history_entries,
    get_history_entry,
    list_history,
    list_history_versions,
    record_history,
    record_optimization,
)
from app.utils.text import strip_comments_preserve_lines

router = APIRouter()


def _validate_cpp_source(code: str, *, suggest_fix: bool = False) -> CodeValidationResponse:
    """Use the same syntax gate for live editor feedback and model requests.

    ``suggest_fix`` is opt-in: the editor endpoint asks for a previewable
    punctuation fix alongside a syntax error, while ``/analyze`` keeps its
    response contract untouched and pays nothing for the extra passes.
    """
    root = cpp_parser.parse(code)
    if root is None:
        raise HTTPException(
            status_code=503,
            detail="C++ validation is unavailable. Restore the C++ parser and try again.",
        )
    if not any(node.type != "comment" for node in root.named_children):
        return CodeValidationResponse(
            valid=False, message="Only C++ source code is supported. Add a C++ function or program."
        )
    if root.has_error:
        wrapped = f"void __snippet__() {{\n{code}\n}}"
        wrapped_root = cpp_parser.parse(wrapped)
        if wrapped_root is not None and not wrapped_root.has_error:
            return CodeValidationResponse(
                valid=True, message="C++ syntax checked. Ready to analyze."
            )

        node = root
        while not node.is_error and not node.is_missing:
            child = next((child for child in node.children if child.has_error), None)
            if child is None:
                break
            node = child
        line = node.start_point.row + 1
        return CodeValidationResponse(
            valid=False,
            message=f"Only C++ source code is supported. Check the syntax near line {line}. "
            "Finish your statement and check for missing semicolons or brackets.",
            line=line,
            suggested_fix=_suggested_fix(code) if suggest_fix else None,
        )
    return CodeValidationResponse(valid=True, message="C++ syntax checked. Ready to analyze.")


@router.post("/defects", response_model=DefectsResponse)
def defects(request: DefectsRequest) -> DefectsResponse:
    """Report what the compiler, cppcheck and the parse tree can establish.

    Deliberately does not call the model. Measured on seven planted defect
    classes, the shipped 1.5B named **one** - as an aside inside an `Input:`
    line - while these tiers name **seven**, and the model carries a
    confidently-false description on 30% of answers. Nothing here would be
    improved by a training run either: these are decidable properties of the
    source, and the compiler already computes most of them internally.

    No authentication, matching ``/validate-code``: it reads the submitted text,
    writes nothing and stores nothing, so there is no history to attribute.

    ``run_code`` is off unless asked for. Tier 4 compiles and executes the
    submission with a timeout as its only restraint and no sandbox, which is a
    decision for the caller rather than a default.

    :param request: the source, and whether to run it.
    :return: the findings, the compile error if there is one, and which tiers ran.
    """
    report = defect_checks.check(request.code, run_code=request.run_code)
    return DefectsResponse(
        input_code=request.code,
        compile_error=report.compile_error,
        findings=[
            DefectFinding(
                rule=finding.rule,
                line=finding.line,
                code=finding.code,
                message=finding.message,
                certain=finding.certain,
                tier=finding.tier,
            )
            for finding in report.findings
        ],
        tiers_run=defect_checks.tiers_available(),
    )


def _suggested_fix(code: str) -> SuggestedFix | None:
    """Turn a parser-reported missing token into a gated, previewable proposal.

    Problem solved: the editor wants "here is the fix" with its syntax error,
    but only when the fix actually passes the same gate that rejected the
    original. Why re-validate with ``suggest_fix`` off: the candidate must be
    judged by the plain gate, or a fix proposing a fix would recurse.

    :param code: the invalid source as submitted.
    :return: the schema-ready fix, or ``None`` when no safe fix exists.
    """
    candidate = suggest_quick_fix(code)
    if candidate is None or not _validate_cpp_source(candidate.code).valid:
        return None
    return SuggestedFix(
        code=candidate.code,
        description=candidate.description,
        edits=[
            CodeFixEdit(line=edit.line, before=edit.before, after=edit.after)
            for edit in candidate.edits
        ],
    )


@router.post("/validate-code", response_model=CodeValidationResponse)
def validate_code(payload: CodeValidationRequest) -> CodeValidationResponse:
    """Check editor input without authentication, inference, execution, or history writes.

    A syntax error also carries ``suggested_fix`` when tree-sitter named the
    missing token; the client previews it and applies it only on user action.
    """
    return _validate_cpp_source(payload.code, suggest_fix=True)


def _anchor_from_item(item: dict[str, object]) -> Anchor:
    """Build a checked anchor from the model's normalized line-comment dict."""
    line = item.get("line")
    if not isinstance(line, int):
        line = int(str(line))
    return Anchor(
        line=line,
        code=str(item.get("code", "")),
        comment=str(item.get("comment", "")),
        placement=str(item.get("placement", "inline")),
    )


def _translated_line_comments(items: list[dict[str, object]]) -> list[dict[str, object]]:
    """Translate anchor comments without touching their line or quoted code."""
    translated = []
    for item in items:
        translated.append(
            {
                **item,
                "comment": translation_service.to_roman_urdu(str(item.get("comment", ""))),
            }
        )
    return translated


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    # Documentation only: the handler still reads the header itself. This is
    # what puts the Authorize button on /docs.
    dependencies=[Depends(bearer_scheme)],
    response_model_include={
        "input_code",
        "commented_code",
        "explanation",
        "needs_review",
        "review_reasons",
        "functions",
    },
)
def analyze(
    payload: AnalyzeRequest,
    authorization: str | None = Header(default=None),
) -> AnalyzeResponse:
    """Run the full code-review pipeline, with optional authenticated history.

    Problem solved: this is the one entry point the mobile client calls. Why
    staged pipeline: static analysis (fast) feeds the internal rule-based
    services, the model feeds the comment/explanation tasks, and optional
    stages (diff, translation) only run when requested.

    :param payload: the validated analysis request.
    :param authorization: optional bearer token header for saving history.
    :return: the combined result, filtered by FastAPI to the public fields.
    :raises HTTPException: 401 if an invalid token is sent, 503 if the model cannot load.
    """
    user = require_user(authorization) if authorization else None

    validation = _validate_cpp_source(payload.code)
    if not validation.valid:
        raise HTTPException(status_code=422, detail=validation.message)

    # Strip existing comments/docstrings before caching or sending to the LLM so
    # re-analyzing already-commented code is faster, avoids truncation, and never
    # echoes stale or duplicate comments. Deterministic checks still see clean code.
    llm_code = strip_comments_preserve_lines(payload.code)
    if not llm_code.strip():
        llm_code = payload.code

    try:
        from app.core.database import get_cached_response

        cached = get_cached_response("analyze", llm_code)
        if cached:
            return AnalyzeResponse.model_validate_json(cached)
    except Exception:
        pass

    # Phase 3 — deterministic static analysis (cheap; feeds the rule-based
    # services below, never a model prompt).
    analysis = static_analyze(llm_code, language=payload.language)

    # Shared AI backend: run on comment-stripped code for speed and accuracy.
    try:
        raw = model_service.run_model(llm_code, analysis=analysis)
    except (FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    # Task-specific NLP services (each owns its rule-engine / AI-model choice).
    commented_code = comment_service.generate(
        llm_code, raw.commented_code, verified=raw.verified
    )
    explanation = explanation_service.generate(llm_code, raw.explanation)
    suggestions = review_service.generate_suggestions(analysis)
    documentation = documentation_service.generate(analysis)

    # Safety gate: flag commented code the compiler rejects so clearly broken
    # model output is surfaced for human review rather than trusted blindly.
    # An anchored backend never regenerates the source, so its output can only
    # fail this if the submission itself does not compile — and the gate is a
    # compiler subprocess with a 20-second timeout whose answer is then thrown
    # away. Only pay for it when a backend actually rewrote the code.
    syntax_ok = True
    if not raw.verified:
        syntax_ok, _ = check_cpp_syntax(commented_code)

    # `needs_review` keeps its name and type because an Android client reads it,
    # but the old rule made it a poor signal: an anchored backend can only fail
    # the syntax gate if the *submission* does not compile, so it answered false
    # on every well-formed request — including ones where comments were thrown
    # away for being untrue of their line. Discarded anchors mean the model was
    # drifting on this input, and what survived deserves a second look.
    stats = raw.anchor_stats or {}
    discarded = stats.get("dropped", 0) + stats.get("rejected_semantic", 0)

    review_reasons: list[str] = []
    suspicious = detect_suspicious_logic(payload.code)
    if suspicious:
        review_reasons.extend(suspicious)
    if not syntax_ok and not raw.verified:
        review_reasons.append("C++ syntax check failed on generated code.")
    if discarded > 0:
        review_reasons.append(
            f"{discarded} comment anchor(s) were dropped or refuted by syntax rules."
        )

    needs_review = len(review_reasons) > 0

    # Phase 4 — only when the client sent a previous version.
    change_analysis = None
    if payload.old_code:
        change_analysis = diff_service.compare(payload.old_code, payload.code)

    # Phase 10 — only when Roman Urdu was requested.
    translation = None
    line_comment_items = raw.line_comments
    if translation_service.is_roman_urdu(payload.output_language):
        explanation = translation_service.to_roman_urdu(explanation)
        translation = explanation
        if raw.verified and raw.line_comments:
            line_comment_items = _translated_line_comments(raw.line_comments)
            commented_code = render_commented_code(
                llm_code,
                [_anchor_from_item(item) for item in line_comment_items],
            )

    fn_analyses = extract_analysis_functions(
        code=llm_code,
        commented_code=commented_code,
        analysis=analysis,
        docs=documentation,
        global_explanation=explanation,
    )

    response = AnalyzeResponse(
        input_code=payload.code.strip(),
        commented_code=commented_code,
        explanation=explanation,
        functions=fn_analyses,
        analysis=analysis,
        suggestions=suggestions,
        documentation=documentation,
        change_analysis=change_analysis,
        translation=translation,
        line_comments=[LineComment(**item) for item in line_comment_items],
        anchor_stats=AnchorStats(**raw.anchor_stats) if raw.anchor_stats else None,
        verified_comments=raw.verified,
        needs_review=needs_review,
        review_reasons=review_reasons,
    )

    if user is not None:
        record_history(
            user_id=user.id,
            input_code=response.input_code,
            commented_code=response.commented_code,
            explanation=response.explanation,
            source=payload.source,
            title=payload.title,
            parent_id=payload.parent_id,
        )
        try:
            from app.core.database import increment_user_stat

            increment_user_stat(user.id, "analyze_count")
        except Exception:
            pass

    try:
        from app.core.database import set_cached_response

        set_cached_response("analyze", llm_code, response.model_dump_json())
    except Exception:
        pass

    return response


@router.post(
    "/optimize",
    response_model=OptimizeResponse,
    dependencies=[Depends(bearer_scheme)],
)
def optimize(
    payload: OptimizeRequest,
    authorization: str | None = Header(default=None),
) -> OptimizeResponse:
    """Return a faster version of the submitted code, if one can be proven.

    Problem solved: commenting and explaining describe code; this changes it,
    which is a different promise. A rewrite that is merely plausible is worse
    than none, so the proposal is compiled beside the original, both are run on
    the same inputs, and it is only returned when the outputs agree.

    Why the original comes back on failure rather than an error: a client
    asking for a faster version should never be handed code that computes
    something else, and should never be handed nothing either. ``changed`` and
    ``verified`` say which case this is.

    :param payload: the code to optimize.
    :param authorization: bearer token header (may be ``None`` -> 401).
    :return: the code to show plus the evidence for it.
    :raises HTTPException: 401 if unauthenticated.
    """
    user = require_user(authorization)

    try:
        from app.core.database import get_cached_response

        cached = get_cached_response("optimize", payload.code)
        if cached:
            return OptimizeResponse.model_validate_json(cached)
    except Exception:
        pass
    user = None
    if payload.source != "web":
        user = require_user(authorization)
    elif authorization:
        try:
            user = require_user(authorization)
        except HTTPException:
            user = None

    try:
        result = optimization_service.optimize_checked(
            payload.code,
            mode=payload.mode,
            allow_unverified=payload.source in ("web", "android"),
        )
    except TypeError:
        result = optimization_service.optimize_checked(payload.code)

    optimized_code = result.code
    commented_code = ""
    # Commenting runs whether or not a rewrite was accepted. It used to be gated
    # on `changed`, which was invisible while almost every proposal was
    # accepted - and became visible the moment the gate started correctly
    # refusing unexaminable ones: the page went from commented code to raw
    # source with no explanation. The comments describe the code being shown,
    # so they are worth having either way.
    if optimized_code:
        try:
            from app.core.config import MODEL_BACKEND
            from app.model_processing.anchors import render_commented_code
            from app.services import cpp_review_service as review_service

            is_gguf_backend = MODEL_BACKEND in ("cpp_reviewer_gguf", "qwen_gguf", "llm_gguf")

            if (
                result.changed
                and is_gguf_backend
                and result.isolated_proposal
                and result.target_fn_name
            ):
                import re

                # Comment the original, comment the rewritten function on its
                # own, then splice the second into the first so the rest of the
                # file keeps the comments it already earned.
                orig_anchors, _, _ = review_service.annotate(payload.code)
                full_commented = render_commented_code(payload.code, orig_anchors)

                isolated_anchors, _, _ = review_service.annotate(result.isolated_proposal)
                commented_isolated = render_commented_code(
                    result.isolated_proposal, isolated_anchors
                )

                fn_name = result.target_fn_name
                fn_pattern = (
                    rf"(/\*\*[\s\S]*?\*/\s*)?[A-Za-z_]\w*[\s\*&]+\b{re.escape(fn_name)}"
                    rf"\s*\([^)]*\)\s*\{{[\s\S]*?\n\}}"
                )
                spliced = re.sub(fn_pattern, commented_isolated, full_commented)
                if spliced and fn_name in spliced:
                    optimized_code = spliced
            elif not result.changed and is_gguf_backend:
                # Nothing was rewritten, so annotate what the user sent - into
                # `commented_code`, never into `code`. Two tests pin the promise
                # that a rejected rewrite hands back the caller's own source
                # byte-for-byte, and annotating it in place broke both.
                anchors, _, _ = review_service.annotate(result.code)
                commented_code = render_commented_code(result.code, anchors)

            if result.changed and not has_meaningful_comments(optimized_code):
                optimized_code = generate_rule_based_comments(optimized_code)
            if not result.changed and not commented_code:
                commented_code = generate_rule_based_comments(result.code)
        except Exception as exc:
            import logging

            logging.getLogger(__name__).warning(
                "Failed to generate AI comments on optimize: %s", exc
            )
            if result.changed and not has_meaningful_comments(optimized_code):
                optimized_code = generate_rule_based_comments(optimized_code)

    explanation_text = ""
    try:
        from app.core.config import MODEL_BACKEND

        if MODEL_BACKEND in ("cpp_reviewer_gguf", "qwen_gguf", "llm_gguf"):
            from app.services import cpp_review_service as review_service

            raw_expl = review_service.explain(optimized_code)
            explanation_text = explanation_service.generate(optimized_code, raw_expl)
        else:
            explanation_text = explanation_service.generate(optimized_code)
    except Exception as exc:
        import logging

        logging.getLogger(__name__).warning("Failed to generate explanation for optimize: %s", exc)
        explanation_text = explanation_service.generate(optimized_code)

    if result.changed and optimized_code:
        try:
            # Strip ephemeral single-line function labels so full Doxygen docblocks attach cleanly
            import re

            pattern = (
                r"(?m)^[ \t]*//\s*(?:Define the function\s+\w+|"
                r"Iterative stack rewrite[^\n]*)[ \t]*\n?"
            )
            cleaned_code = re.sub(pattern, "", optimized_code)
            # Ensure multi-line function doc comments (/** ... */) attach above functions
            from app.model_processing.anchors import render_commented_code
            from app.model_processing.function_comments import attach_function_doc_comments

            doc_anchors = attach_function_doc_comments(cleaned_code, [], explanation_text)
            if doc_anchors:
                optimized_code = render_commented_code(cleaned_code, doc_anchors)
            else:
                optimized_code = cleaned_code
        except Exception as exc:
            import logging

            logging.getLogger(__name__).warning(
                "Failed to attach doc comments on optimize: %s", exc
            )

    # Say what changed and why. The reasons come from the deterministic checks
    # run against the *original*, not from the model: a line is reported as
    # removed because the diff says so, and it is given a motive only when the
    # compiler, cppcheck or the parse tree established one. Costs one compiler
    # invocation, against the ~25s the model already took.
    changes: list[ChangeExplanation] = []
    changes_summary = ""
    diff: list[DiffRow] = []
    if result.changed and optimized_code:
        try:
            findings = defect_checks.check(payload.code).findings
            explained = change_explanation.explain(payload.code, optimized_code, findings)
            # The summary counts everything; the list is capped. A rewrite that
            # restructures a whole function produces dozens of rows, and a wall
            # of them hides the one line that carries a reason.
            changes_summary = change_explanation.summarise(explained)
            diff = [
                DiffRow(kind=row.kind, old_line=row.old_line, new_line=row.new_line, text=row.text)
                for row in change_explanation.unified(payload.code, optimized_code)
            ]
            explained = change_explanation.most_informative(explained, limit=10)
            changes = [
                ChangeExplanation(
                    kind=change.kind,
                    line=change.line,
                    code=change.code,
                    reason=change.reason,
                    rule=change.rule,
                )
                for change in explained
            ]
        except Exception:  # noqa: BLE001 - explaining a rewrite must never fail one
            changes, changes_summary, diff = [], "", []

    fn_optimizations = extract_optimization_functions(
        code=payload.code,
        optimized_code=optimized_code,
        result=result,
        changes=changes,
    )

    response = OptimizeResponse(
        input_code=payload.code.strip(),
        code=optimized_code,
        changed=result.changed,
        verified=result.verified,
        speedup=round(result.speedup, 2),
        note=result.note,
        explanation=explanation_text,
        changes=changes,
        changes_summary=changes_summary,
        commented_code=commented_code or optimized_code,
        diff=diff,
        functions=fn_optimizations,
    )

    if user is not None:
        record_optimization(
            user_id=user.id,
            input_code=payload.code.strip(),
            optimized_code=optimized_code,
            optimization_verified=result.verified,
            speedup=round(result.speedup, 2),
            optimization_note=result.note,
            commented_code=commented_code or optimized_code,
            explanation=explanation_text,
            source=payload.source,
            title=payload.title,
            parent_id=payload.parent_id,
        )
        try:
            from app.core.database import increment_user_stat

            increment_user_stat(user.id, "optimize_count")
        except Exception:
            pass

    try:
        from app.core.database import set_cached_response

        set_cached_response("optimize", payload.code, response.model_dump_json())
    except Exception:
        pass

    return response


@router.get(
    "/analyze/history",
    response_model=HistoryListResponse,
    dependencies=[Depends(bearer_scheme)],
)
def analyze_history(
    authorization: str | None = Header(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> HistoryListResponse:
    """Return paginated analysis history for the authenticated user.

    Problem solved: lets the client show past reviews. Why paginated: history
    can grow large, so we bound the response with ``limit``/``offset``.

    :param authorization: bearer token header.
    :param limit: max items to return (1-100).
    :param offset: items to skip from the start.
    :return: a page of history items with total count.
    :raises HTTPException: 401 if unauthenticated.
    """
    user = require_user(authorization)

    try:
        from app.core.database import get_cached_response

        cached = get_cached_response("optimize", payload.code)
        if cached:
            return OptimizeResponse.model_validate_json(cached)
    except Exception:
        pass
    user = require_user(authorization)
    items, total = list_history(user_id=user.id, limit=limit, offset=offset)
    return HistoryListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/analyze/history/diff",
    response_model=HistoryDiffResponse,
    dependencies=[Depends(bearer_scheme)],
)
def analyze_history_diff(
    old_id: int = Query(..., gt=0),
    new_id: int = Query(..., gt=0),
    authorization: str | None = Header(default=None),
) -> HistoryDiffResponse:
    """Compare two history versions (function-level AST delta + line-by-line diff)."""
    user = require_user(authorization)
    result = diff_history_entries(user_id=user.id, old_id=old_id, new_id=new_id)
    if result is None:
        raise HTTPException(status_code=404, detail="One or both history entries not found")
    return result


@router.get(
    "/analyze/history/{entry_id}/versions",
    response_model=HistoryVersionsResponse,
    dependencies=[Depends(bearer_scheme)],
)
def analyze_history_versions(
    entry_id: int,
    authorization: str | None = Header(default=None),
) -> HistoryVersionsResponse:
    """Return every version (v1, v2, v3...) linked to `entry_id`, newest first."""
    user = require_user(authorization)
    result = list_history_versions(user_id=user.id, entry_id=entry_id)
    if result is None:
        raise HTTPException(status_code=404, detail="History entry not found")
    return result


@router.get(
    "/analyze/history/{entry_id}",
    response_model=HistoryEntry,
    dependencies=[Depends(bearer_scheme)],
)
def analyze_history_detail(
    entry_id: int,
    authorization: str | None = Header(default=None),
) -> HistoryEntry:
    """Return a single history entry by ID for the authenticated user.

    :param entry_id: ID of the history record.
    :param authorization: bearer token header.
    :return: HistoryEntry item with optimization fields.
    :raises HTTPException: 401 if unauthenticated, 404 if not found.
    """
    user = require_user(authorization)
    entry = get_history_entry(user_id=user.id, entry_id=entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="History entry not found")
    return entry


@router.post("/deduplicate")
def deduplicate(payload: dict) -> dict:
    """Detect and remove duplicate code blocks across multiple submitted files."""
    from app.services.deduplication_service import deduplicate_files

    files = payload.get("files")
    if not isinstance(files, list) or not files:
        raise HTTPException(status_code=400, detail="Request must include a non-empty 'files' list")
    return deduplicate_files(files)


@router.get("/users/top")
def top_users(sort_by: str = "total", limit: int = 10) -> dict:
    """Return top users sorted by total, optimize, or analyze counts."""
    from app.core.database import get_top_users

    if sort_by not in ("total", "optimize", "analyze"):
        sort_by = "total"
    return {"sort_by": sort_by, "users": get_top_users(sort_by=sort_by, limit=limit)}
