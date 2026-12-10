import re
from typing import Any

from app.parsers import cpp_parser


def _normalize_line(line: str) -> str:
    """Strip single-line comments and collapse whitespace for duplicate comparison."""
    no_comment = re.sub(r"//.*$", "", line)
    return " ".join(no_comment.strip().split())


def _normalize_ast_node(node: Any) -> str:
    """
    Serialize a Tree-sitter AST node into a canonical token signature.
    Identifiers are alpha-renamed (id_0, id_1, ...) in order of appearance so
    Type-2 clones (identical logic with renamed variables) match with zero
    false positives, while comments and formatting are ignored.
    """
    id_map: dict[str, str] = {}
    tokens: list[str] = []

    def walk(n: Any) -> None:
        if n.type == "comment":
            return
        if n.child_count == 0:
            text = cpp_parser.node_text(n)
            if n.type == "identifier":
                if text not in id_map:
                    id_map[text] = f"id_{len(id_map)}"
                tokens.append(id_map[text])
            else:
                tokens.append(text)
            return
        for child in n.children:
            walk(child)

    walk(node)
    return " ".join(tokens)


def _deduplicate_with_tree_sitter(files: list[dict[str, str]]) -> dict[str, Any]:
    """AST-based duplicate function detection and removal using Tree-sitter."""
    seen: dict[str, tuple[str, int]] = {}  # normalized_ast -> (file_name, start_line)
    duplicates: list[dict[str, Any]] = []
    deduplicated_files: list[dict[str, str]] = []

    for f in files:
        name = f.get("name", "untitled.cpp")
        content = f.get("content", "")
        root = cpp_parser.parse(content)
        if root is None:
            # Fallback for this file if parse failed
            deduplicated_files.append({"name": name, "content": content})
            continue

        lines = content.splitlines()
        remove_line_ranges: list[tuple[int, int]] = []

        for fn_node in cpp_parser.iter_descendants(root, {"function_definition"}):
            start_line = fn_node.start_point[0] + 1
            end_line = fn_node.end_point[0] + 1
            sig = _normalize_ast_node(fn_node)
            if not sig:
                continue

            if sig in seen:
                orig_file, orig_line = seen[sig]
                snippet = "\n".join(lines[start_line - 1 : min(end_line, start_line + 2)])
                duplicates.append(
                    {
                        "file": name,
                        "start_line": start_line,
                        "end_line": end_line,
                        "duplicate_of_file": orig_file,
                        "duplicate_of_line": orig_line,
                        "snippet": snippet,
                    }
                )
                remove_line_ranges.append((start_line, end_line))
            else:
                seen[sig] = (name, start_line)

        if not remove_line_ranges:
            deduplicated_files.append({"name": name, "content": content})
        else:
            kept = [
                line
                for idx, line in enumerate(lines, start=1)
                if not any(s <= idx <= e for s, e in remove_line_ranges)
            ]
            deduplicated_files.append({"name": name, "content": "\n".join(kept).strip()})

    return {
        "duplicates": duplicates,
        "deduplicated_files": deduplicated_files,
        "total_duplicates": len(duplicates),
    }


def _extract_blocks(content: str) -> list[tuple[int, int, str, list[str]]]:
    """Fallback brace-delimited block extractor when Tree-sitter is unavailable."""
    lines = content.splitlines()
    blocks: list[tuple[int, int, str, list[str]]] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue

        start = i
        if "{" in line or (i + 1 < n and "{" in lines[i + 1] and not line.strip().startswith("#")):
            j = i
            depth = 0
            seen_open = False
            while j < n:
                depth += lines[j].count("{") - lines[j].count("}")
                if "{" in lines[j]:
                    seen_open = True
                j += 1
                if seen_open and depth <= 0:
                    break
            raw = lines[start:j]
            norm = "\n".join(filter(None, (_normalize_line(l) for l in raw)))
            if norm:
                blocks.append((start + 1, j, norm, raw))
            i = j
        else:
            norm = _normalize_line(line)
            if norm:
                blocks.append((start + 1, start + 1, norm, [line]))
            i += 1

    return blocks


def deduplicate_files(files: list[dict[str, str]]) -> dict[str, Any]:
    """
    Detect and remove duplicate code across multiple files.
    Uses Tree-sitter AST comparison when available, falling back to
    normalized brace-block matching otherwise.
    """
    if cpp_parser.is_available():
        return _deduplicate_with_tree_sitter(files)

    seen: dict[str, tuple[str, int]] = {}
    duplicates: list[dict[str, Any]] = []
    deduplicated_files: list[dict[str, str]] = []

    for f in files:
        name = f.get("name", "untitled.cpp")
        content = f.get("content", "")
        blocks = _extract_blocks(content)
        kept_lines: list[str] = []

        for start_line, end_line, norm, raw in blocks:
            is_multiline = len([l for l in raw if _normalize_line(l)]) >= 2
            if is_multiline and norm in seen:
                orig_file, orig_line = seen[norm]
                duplicates.append(
                    {
                        "file": name,
                        "start_line": start_line,
                        "end_line": end_line,
                        "duplicate_of_file": orig_file,
                        "duplicate_of_line": orig_line,
                        "snippet": "\n".join(raw[:3]),
                    }
                )
            else:
                if is_multiline:
                    seen[norm] = (name, start_line)
                kept_lines.extend(raw)
                kept_lines.append("")

        deduplicated_files.append({"name": name, "content": "\n".join(kept_lines).strip()})

    return {
        "duplicates": duplicates,
        "deduplicated_files": deduplicated_files,
        "total_duplicates": len(duplicates),
    }
