import os
from pathlib import Path
import networkx as nx
from parser import CodeParser
from graph_builder import GraphBuilder
from reporter import Reporter
from structures import Finding
from main import analyze_project

FIXTURES = Path(__file__).resolve().parents[0] / "fixtures"


def test_parser_extracts_functions_and_classes(tmp_path):
    # Arrange: write a small source file
    src = """
def foo(x):
    y = bar(x)
    return y


def bar(v):
    return v * 2


class C:
    def m(self, z):
        return bar(z)
""".strip()
    f = tmp_path / "sample.py"
    f.write_text(src, encoding="utf-8")

    # Act
    cp = CodeParser(language_name="python")
    module = cp.parse_to_usn(str(f))

    # Assert
    func_names = {fn.name for fn in module.functions}
    class_names = {cls.name for cls in module.classes}
    method_names = {m.name for cls in module.classes for m in cls.methods}
    assert "foo" in func_names and "bar" in func_names
    assert "C" in class_names
    assert "m" in method_names


def test_graph_builder_creates_nodes_and_edges(tmp_path):
    # Arrange: reuse the parser on the simple fixture
    fixture_file = FIXTURES / "simple_repo" / "mod.py"
    cp = CodeParser(language_name="python")
    module = cp.parse_to_usn(str(fixture_file))

    # Act
    gb = GraphBuilder([module])
    g = gb.build()

    # Assert: nodes and edges exist
    assert g.number_of_nodes() > 0
    assert g.number_of_edges() > 0
    # contains edges from module to functions/classes
    contains_edges = [(u, v, d) for u, v, d in g.edges(data=True) if d.get("type") == "CONTAINS"]
    assert len(contains_edges) > 0


def test_reporter_outputs_markdown_and_json(tmp_path):
    # Arrange
    findings = [
        Finding(type="X", message="msg", filepath="/f.py", start_line=1, severity="High", context={"a": 1}),
        Finding(type="Y", message="msg2", filepath="/g.py", start_line=2, severity="Low", context={}),
    ]
    r = Reporter(findings)
    md = tmp_path / "report.md"
    js = tmp_path / "report.json"

    # Act
    r.to_markdown(str(md))
    r.to_json(str(js))

    # Assert
    md_text = md.read_text(encoding="utf-8")
    js_text = js.read_text(encoding="utf-8")
    assert "# Code Analysis Report" in md_text
    assert "[High]" in md_text  # High severity should appear
    assert js_text.startswith("[") and "]" in js_text  # basic json array


def test_pipeline_simple_repo(tmp_path):
    # Arrange: copy fixture folder into temp dir
    target = tmp_path / "simple_repo"
    os.makedirs(target, exist_ok=True)
    dst = target / "mod.py"
    src = FIXTURES / "simple_repo" / "mod.py"
    dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

    # Act (default unified dir: ckg_output under project path)
    analyze_project(str(target))

    # Assert: outputs exist and graph has nodes
    outdir = target / "ckg_output"
    graph_path = outdir / "code_knowledge_graph.graphml"
    assert graph_path.exists(), "GraphML should be generated"
    g = nx.read_graphml(str(graph_path))
    assert len(g.nodes) > 0

    md = outdir / "report.md"
    js = outdir / "report.json"
    assert md.exists() and js.exists(), "Reports should be generated"
    assert "# Code Analysis Report" in md.read_text(encoding="utf-8")


def test_pipeline_nested_repo(tmp_path):
    # Arrange
    target = tmp_path / "nested_repo"
    os.makedirs(target / "pkg", exist_ok=True)
    for name in ("a.py", "utils.py"):
        fsrc = FIXTURES / "nested_repo" / "pkg" / name
        fdst = target / "pkg" / name
        fdst.write_text(fsrc.read_text(encoding="utf-8"), encoding="utf-8")

    # Act
    analyze_project(str(target))

    # Assert: verify IMPORTS edges exist in graph
    g = nx.read_graphml(str(target / "ckg_output" / "code_knowledge_graph.graphml"))
    has_imports_edge = any(d.get("type") == "IMPORTS" for _, _, d in g.edges(data=True))
    assert has_imports_edge, "Expected at least one IMPORTS edge"


def test_pipeline_empty_repo(tmp_path):
    # Arrange: create empty folder
    target = tmp_path / "empty"
    os.makedirs(target, exist_ok=True)

    # Act
    analyze_project(str(target))

    # Assert: no python files -> empty reports exist under default unified dir
    outdir = target / "ckg_output"
    md = outdir / "report.md"
    js = outdir / "report.json"
    assert md.exists() and js.exists(), "Empty reports should be generated"
    assert "No issues found" in md.read_text(encoding="utf-8")
    assert js.read_text(encoding="utf-8").strip() == "[]"


def test_pipeline_output_dir_override(tmp_path):
    # Arrange: copy fixture folder into temp dir
    target = tmp_path / "override_repo"
    os.makedirs(target, exist_ok=True)
    dst = target / "mod.py"
    src = FIXTURES / "simple_repo" / "mod.py"
    dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

    # Act: use custom relative output dir
    custom_out = "my_outputs"
    analyze_project(str(target), output_dir=custom_out)

    # Assert: files under the override directory
    outdir = target / custom_out
    graph_path = outdir / "code_knowledge_graph.graphml"
    md = outdir / "report.md"
    js = outdir / "report.json"
    assert graph_path.exists() and md.exists() and js.exists()
    g = nx.read_graphml(str(graph_path))
    assert len(g.nodes) > 0
