"""Deterministic Tree-sitter AST rule checker for C++ quiz submissions.

Reuses ``app.parsers.cpp_parser`` and ``app.services.analyzer`` helpers so
rules like ``linked_list``, ``bst``, ``recursion``, and ``no_loops`` are
checked without calling an LLM or executing untrusted student binaries.
"""

from __future__ import annotations

import re
from typing import Any

from app.parsers import cpp_parser
from app.services import analyzer

SUPPORTED_RULES: tuple[str, ...] = (
    "recursion",
    "no_loops",
    "linked_list",
    "bst",
    "array",
    "vector",
    "stack",
    "queue",
    "map",
)

_LOOP_TYPES = {"for_statement", "for_range_loop", "while_statement", "do_statement"}
_COMPARISON_OPS = {"<", ">", "<=", ">="}
_RULE_ALIASES: dict[str, str] = {
    "arrays": "array",
    "vectors": "vector",
    "stacks": "stack",
    "queues": "queue",
    "maps": "map",
    "linked list": "linked_list",
    "linked-list": "linked_list",
    "binary search tree": "bst",
    "no loops": "no_loops",
    "no-loops": "no_loops",
    "recursive": "recursion",
}
_COMMENT_RE = re.compile(r"//[^\n]*|/\*[\s\S]*?\*/")


def _strip_comments(code: str) -> str:
    return _COMMENT_RE.sub(" ", code)


def _term_present(code: str, term: str) -> bool:
    if re.fullmatch(r"\w+", term):
        return re.search(rf"\b{re.escape(term)}\b", code, re.IGNORECASE) is not None
    return term.lower() in code.lower()


def _find_self_ref_structs(root: Any) -> list[tuple[str, int]]:
    """Return ``(struct_name, self_pointer_field_count)`` for every struct/class."""
    results: list[tuple[str, int]] = []
    for node in cpp_parser.iter_descendants(root, {"struct_specifier", "class_specifier"}):
        name_node = node.child_by_field_name("name")
        body_node = node.child_by_field_name("body")
        if name_node is None or body_node is None:
            continue
        struct_name = cpp_parser.node_text(name_node).strip()
        if not struct_name:
            continue

        self_ptr_count = 0
        for field in cpp_parser.iter_descendants(body_node, {"field_declaration"}):
            type_node = field.child_by_field_name("type")
            if type_node is None:
                continue
            type_text = cpp_parser.node_text(type_node).strip()
            if struct_name not in re.findall(r"\b\w+\b", type_text):
                continue
            declarators = list(cpp_parser.iter_descendants(field, {"pointer_declarator"}))
            if declarators or "*" in cpp_parser.node_text(field):
                self_ptr_count += max(1, len(declarators))
        if self_ptr_count > 0:
            results.append((struct_name, self_ptr_count))
    return results


def _has_ordering_comparison(root: Any) -> bool:
    for node in cpp_parser.iter_descendants(root, {"binary_expression"}):
        op = node.child_by_field_name("operator")
        if op is not None and cpp_parser.node_text(op).strip() in _COMPARISON_OPS:
            return True
    return False


def _has_recursion(root: Any) -> bool:
    for fn_node in cpp_parser.iter_descendants(root, {"function_definition"}):
        name = analyzer._function_name(fn_node)
        if name and analyzer._is_recursive(fn_node, name):
            return True
    return False


def _has_stl_type(code: str, pattern: str) -> bool:
    return re.search(pattern, code) is not None


def check_rules(code: str, required_rules: list[str]) -> tuple[list[str], list[str], dict[str, str]]:
    """Evaluate ``required_rules`` against ``code``.

    Returns ``(passed, failed, details)``.
    """
    normalized_rules = [r.strip().lower() for r in required_rules if r and r.strip()]
    if not normalized_rules:
        return [], [], {}

    root = cpp_parser.parse(code)
    passed: list[str] = []
    failed: list[str] = []
    details: dict[str, str] = {}

    if root is None:
        for rule in normalized_rules:
            failed.append(rule)
            details[rule] = "C++ AST parser is unavailable"
        return passed, failed, details

    self_refs = _find_self_ref_structs(root)
    has_loops = any(True for _ in cpp_parser.iter_descendants(root, _LOOP_TYPES))
    has_ordering = _has_ordering_comparison(root)
    code_no_comments = _strip_comments(code)

    for raw_rule in normalized_rules:
        rule = _RULE_ALIASES.get(raw_rule, raw_rule)
        ok = False
        reason = ""

        if rule == "recursion":
            ok = _has_recursion(root)
            reason = "Recursive function found" if ok else "No recursive function detected"
        elif rule == "no_loops":
            ok = not has_loops
            reason = "No loops used" if ok else "Loop statement detected (for/while/do)"
        elif rule == "linked_list":
            node_struct = next((name for name, count in self_refs if count >= 1), None)
            if node_struct:
                ok = True
                reason = f"Self-referential node struct '{node_struct}' found"
            elif _has_stl_type(code, r"\b(std::)?(forward_list|list)\s*<"):
                ok = True
                reason = "STL list/forward_list detected"
            else:
                reason = "No linked list node (self-referential pointer) or std::list found"
        elif rule == "bst":
            tree_struct = next((name for name, count in self_refs if count >= 2), None)
            if tree_struct and has_ordering:
                ok = True
                reason = f"BST node struct '{tree_struct}' with ordering comparisons found"
            elif not tree_struct:
                reason = "No binary tree node with two self-referential pointers (e.g. left/right)"
            else:
                reason = "Tree node found, but no ordering comparison (<, >, <=, >=) detected"
        elif rule == "array":
            has_arr_decl = any(True for _ in cpp_parser.iter_descendants(root, {"array_declarator"}))
            ok = has_arr_decl or _has_stl_type(code, r"\b(std::)?array\s*<")
            reason = "Array usage found" if ok else "No C-style array or std::array found"
        elif rule == "vector":
            ok = _has_stl_type(code, r"\b(std::)?vector\s*<")
            reason = "std::vector usage found" if ok else "No std::vector found"
        elif rule == "stack":
            ok = _has_stl_type(code, r"\b(std::)?stack\s*<")
            reason = "std::stack usage found" if ok else "No std::stack found"
        elif rule == "queue":
            ok = _has_stl_type(code, r"\b(std::)?(queue|priority_queue|deque)\s*<")
            reason = "Queue container usage found" if ok else "No std::queue/deque found"
        elif rule == "map":
            ok = _has_stl_type(code, r"\b(std::)?(map|unordered_map)\s*<")
            reason = "Map container usage found" if ok else "No std::map/unordered_map found"
        elif rule.startswith("exclude:"):
            term = raw_rule.split(":", 1)[1].strip()
            if not term:
                ok = False
                reason = "Empty custom rule"
            else:
                ok = not _term_present(code_no_comments, term)
                reason = (
                    f"Does not use '{term}'"
                    if ok
                    else f"Forbidden term '{term}' found in code"
                )
        else:
            term = raw_rule.split(":", 1)[1].strip() if rule.startswith("include:") else raw_rule
            if not term:
                ok = False
                reason = "Empty custom rule"
            else:
                ok = _term_present(code_no_comments, term)
                reason = (
                    f"Found required '{term}'"
                    if ok
                    else f"Required '{term}' not found in code"
                )

        if ok:
            passed.append(raw_rule)
        else:
            failed.append(raw_rule)
        details[raw_rule] = reason

    return passed, failed, details
