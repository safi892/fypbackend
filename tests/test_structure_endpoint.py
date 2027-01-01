"""Tests for POST /analyze/structure deterministic AST breakdown."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_structure_splits_functions_loops_scopes_and_counts():
    cpp = """
int process(int arr[], int n, bool active) {
    int sum = 0;
    if (n > 0 && active) {
        for (int i = 0; i < n; i++) {
            while (arr[i] > 0 || !active) {
                sum += arr[i];
                break;
            }
        }
    } else if (n == 0) {
        return 0;
    } else {
        return -1;
    }
    return sum;
}

int pick(int x) {
    switch (x) {
        case 1:
            return 10;
        default:
            return (x > 2) ? 20 : 30;
    }
}
""".strip()

    res = client.post("/analyze/structure", json={"code": cpp})
    assert res.status_code == 200
    data = res.json()

    # Functions split
    fn_names = [f["name"] for f in data["functions"]]
    assert fn_names == ["process", "pick"]

    # Condition counts
    cond = data["conditions"]
    assert cond["if_count"] == 1
    assert cond["else_if_count"] == 1
    assert cond["else_count"] == 1
    assert cond["switch_count"] == 1
    assert cond["case_count"] == 1
    assert cond["default_count"] == 1
    assert cond["ternary_count"] == 1
    assert cond["total"] == 7

    # Boolean operator counts
    bools = data["booleans"]
    assert bools["and_count"] == 1
    assert bools["or_count"] == 1
    assert bools["not_count"] == 1
    assert bools["total"] == 3

    # Loop counts
    lsum = data["loops_summary"]
    assert lsum["for_count"] == 1
    assert lsum["while_count"] == 1
    assert lsum["do_while_count"] == 0
    assert lsum["range_for_count"] == 0
    assert lsum["total"] == 2

    # Loop scopes & nesting depth
    loops = data["loops"]
    assert len(loops) == 2

    for_loop = loops[0]
    assert for_loop["loop_type"] == "for"
    assert for_loop["nesting_depth"] == 1
    assert [s["kind"] for s in for_loop["scopes"]] == ["function", "condition"]
    assert for_loop["scopes"][0]["label"] == "function process"

    while_loop = loops[1]
    assert while_loop["loop_type"] == "while"
    assert while_loop["nesting_depth"] == 2
    assert [s["kind"] for s in while_loop["scopes"]] == ["function", "condition", "loop"]


def test_structure_single_line_slices_exact_nodes_and_clean_headers():
    cpp = "int f(int a[], int n, bool ok) { if (n > 0 && ok) { for (int i = 0; i < n; i++) { while (a[i] > 0) { break; } } } return 0; }"
    res = client.post("/analyze/structure", json={"code": cpp})
    assert res.status_code == 200
    data = res.json()

    for_loop, while_loop = data["loops"]
    assert for_loop["header"] == "for (int i = 0; i < n; i++)"
    assert for_loop["code"] == "for (int i = 0; i < n; i++) { while (a[i] > 0) { break; } }"
    assert while_loop["header"] == "while (a[i] > 0)"
    assert while_loop["code"] == "while (a[i] > 0) { break; }"
    assert while_loop["scopes"][2]["label"] == "for (int i = 0; i < n; i++)"
