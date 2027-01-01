"""Deterministic Tree-sitter breakdown of C++ functions, loops, scopes & counts.

No LLM is called: every count, loop slice, and scope chain is extracted
directly from the C++ AST produced by ``app.parsers.cpp_parser``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import HTTPException

from app.parsers import cpp_parser
from app.schemas.structure import (
    BooleanCounts,
    ConditionCounts,
    FunctionBreakdown,
    LoopCounts,
    LoopDetail,
    ScopeItem,
    StructureResponse,
)
from app.services.analyzer import _function_name

if TYPE_CHECKING:  # pragma: no cover
    from tree_sitter import Node

_LOOP_TYPE_MAP: dict[str, str] = {
    "for_statement": "for",
    "for_range_loop": "range_for",
    "while_statement": "while",
    "do_statement": "do_while",
}


def _first_line_header(node: Node, max_len: int = 120) -> str:
    text = cpp_parser.node_text(node).strip()
    first = text.splitlines()[0].strip() if text else node.type
    # Trim body on single-line blocks so headers stay clean (e.g. "for (...)" / "while (...)").
    if node.type in _LOOP_TYPE_MAP or node.type == "switch_statement":
        brace_idx = first.find("{")
        if brace_idx != -1:
            first = first[:brace_idx].rstrip()
    elif first.endswith("{"):
        first = first[:-1].rstrip()
    return first[:max_len]


def _slice_node(node: Node) -> str:
    return cpp_parser.node_text(node).strip()


def _is_else_if(if_node: Node) -> bool:
    """True when `if_node` is the direct `alternative` of a parent `else_clause`."""
    parent = if_node.parent
    if parent is None:
        return False
    if parent.type == "else_clause":
        return True
    if parent.type == "if_statement":
        alt = parent.child_by_field_name("alternative")
        return alt is not None and alt.id == if_node.id
    return False


def _has_plain_else(if_node: Node) -> bool:
    """True when `if_node` has an `else` branch that is NOT an `else if`."""
    alt = if_node.child_by_field_name("alternative")
    if alt is None:
        return False
    if alt.type == "else_clause":
        for child in alt.named_children:
            if child.type == "if_statement":
                return False
        return True
    return alt.type != "if_statement"


def _walk_subtree(node: Node) -> list[Node]:
    """Iterative pre-order traversal of `node` and all descendants."""
    result: list[Node] = []
    stack: list[Node] = [node]
    while stack:
        current = stack.pop()
        result.append(current)
        if current.children:
            stack.extend(reversed(current.children))
    return result


def _count_constructs(root: Node) -> tuple[ConditionCounts, BooleanCounts, LoopCounts]:
    cond = ConditionCounts()
    bools = BooleanCounts()
    loops = LoopCounts()

    for node in _walk_subtree(root):
        ntype = node.type

        # Conditions
        if ntype == "if_statement":
            if _is_else_if(node):
                cond.else_if_count += 1
            else:
                cond.if_count += 1
            if _has_plain_else(node):
                cond.else_count += 1
        elif ntype == "switch_statement":
            cond.switch_count += 1
        elif ntype == "case_statement":
            if cpp_parser.node_text(node).lstrip().startswith("default"):
                cond.default_count += 1
            else:
                cond.case_count += 1
        elif ntype == "conditional_expression":
            cond.ternary_count += 1

        # Boolean operators
        elif ntype == "binary_expression":
            op_node = node.child_by_field_name("operator")
            if op_node is not None:
                op = cpp_parser.node_text(op_node).strip()
                if op == "&&":
                    bools.and_count += 1
                elif op == "||":
                    bools.or_count += 1
        elif ntype == "unary_expression":
            op_node = node.child_by_field_name("operator")
            if op_node is not None and cpp_parser.node_text(op_node).strip() == "!":
                bools.not_count += 1

        # Loops
        elif ntype == "for_statement":
            loops.for_count += 1
        elif ntype == "for_range_loop":
            loops.range_for_count += 1
        elif ntype == "while_statement":
            loops.while_count += 1
        elif ntype == "do_statement":
            loops.do_while_count += 1

    cond.total = (
        cond.if_count
        + cond.else_if_count
        + cond.else_count
        + cond.switch_count
        + cond.case_count
        + cond.default_count
        + cond.ternary_count
    )
    bools.total = bools.and_count + bools.or_count + bools.not_count
    loops.total = (
        loops.for_count + loops.range_for_count + loops.while_count + loops.do_while_count
    )
    return cond, bools, loops


def _scope_item_for_node(node: Node) -> ScopeItem | None:
    ntype = node.type
    start_line = node.start_point[0] + 1
    end_line = node.end_point[0] + 1

    if ntype == "function_definition":
        name = _function_name(node) or "<anonymous>"
        return ScopeItem(
            kind="function", label=f"function {name}", start_line=start_line, end_line=end_line
        )
    if ntype in {"class_specifier", "struct_specifier"}:
        name_node = node.child_by_field_name("name")
        kind = "class" if ntype == "class_specifier" else "struct"
        name = cpp_parser.node_text(name_node).strip() if name_node is not None else "<anonymous>"
        return ScopeItem(kind=kind, label=f"{kind} {name}", start_line=start_line, end_line=end_line)
    if ntype == "namespace_definition":
        name_node = node.child_by_field_name("name")
        name = cpp_parser.node_text(name_node).strip() if name_node is not None else "<anonymous>"
        return ScopeItem(
            kind="namespace",
            label=f"namespace {name}",
            start_line=start_line,
            end_line=end_line,
        )
    if ntype == "if_statement":
        kind_label = "else if" if _is_else_if(node) else "if"
        cond_node = node.child_by_field_name("condition")
        cond_text = cpp_parser.node_text(cond_node).strip() if cond_node is not None else ""
        return ScopeItem(
            kind="condition",
            label=f"{kind_label} {cond_text}".strip(),
            start_line=start_line,
            end_line=end_line,
        )
    if ntype == "else_clause":
        return ScopeItem(kind="condition", label="else", start_line=start_line, end_line=end_line)
    if ntype == "switch_statement":
        cond_node = node.child_by_field_name("condition")
        cond_text = cpp_parser.node_text(cond_node).strip() if cond_node is not None else ""
        return ScopeItem(
            kind="condition",
            label=f"switch {cond_text}".strip(),
            start_line=start_line,
            end_line=end_line,
        )
    if ntype == "case_statement":
        return ScopeItem(
            kind="condition",
            label=_first_line_header(node, max_len=60).rstrip(":").strip() + ":",
            start_line=start_line,
            end_line=end_line,
        )
    if ntype in _LOOP_TYPE_MAP:
        return ScopeItem(
            kind="loop",
            label=_first_line_header(node, max_len=80),
            start_line=start_line,
            end_line=end_line,
        )
    return None


def _build_loop_scopes(loop_node: Node) -> tuple[list[ScopeItem], int]:
    """Walk upward from `loop_node` to build outermost→innermost scope chain."""
    scopes: list[ScopeItem] = []
    parent_loops = 0
    curr = loop_node.parent
    while curr is not None:
        if curr.type in _LOOP_TYPE_MAP:
            parent_loops += 1
        item = _scope_item_for_node(curr)
        if item is not None:
            scopes.append(item)
        curr = curr.parent
    scopes.reverse()
    return scopes, parent_loops + 1


def analyze_structure(code: str) -> StructureResponse:
    """Split C++ functions and loops with full scope chains and construct counts."""
    root = cpp_parser.parse(code)
    if root is None:
        raise HTTPException(
            status_code=503,
            detail="C++ parser is unavailable. Restore tree-sitter-cpp and try again.",
        )

    conditions, booleans, loops_summary = _count_constructs(root)

    functions: list[FunctionBreakdown] = []
    loops: list[LoopDetail] = []

    for node in _walk_subtree(root):
        if node.type == "function_definition":
            name = _function_name(node) or "<anonymous>"
            start_line = node.start_point[0] + 1
            end_line = node.end_point[0] + 1
            fn_cond, fn_bool, fn_loop = _count_constructs(node)
            functions.append(
                FunctionBreakdown(
                    name=name,
                    start_line=start_line,
                    end_line=end_line,
                    line_count=end_line - start_line + 1,
                    conditions=fn_cond,
                    booleans=fn_bool,
                    loops=fn_loop,
                    code=_slice_node(node),
                )
            )
        elif node.type in _LOOP_TYPE_MAP:
            start_line = node.start_point[0] + 1
            end_line = node.end_point[0] + 1
            scopes, depth = _build_loop_scopes(node)
            loops.append(
                LoopDetail(
                    id=len(loops) + 1,
                    loop_type=_LOOP_TYPE_MAP[node.type],
                    header=_first_line_header(node),
                    start_line=start_line,
                    end_line=end_line,
                    nesting_depth=depth,
                    scopes=scopes,
                    code=_slice_node(node),
                )
            )

    return StructureResponse(
        conditions=conditions,
        booleans=booleans,
        loops_summary=loops_summary,
        functions=functions,
        loops=loops,
    )
