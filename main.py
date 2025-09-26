import os
import sys
from parser import CodeParser
from graph_builder import GraphBuilder
from analyzer import GraphAnalyzer
from rule_engine import RuleEngine
from reporter import Reporter
import networkx as nx

def analyze_project(project_path: str):
    print(f"Starting analysis for project: {project_path}")
    
    # 1. 解析
    print("\n--- Phase 1: Parsing source files ---")
    parser = CodeParser(language_name='python')
    usn_modules = []
    
    py_files_found = 0
    for root, _, files in os.walk(project_path):
        for file in files:
            if file.endswith('.py'):
                py_files_found += 1
                file_path = os.path.join(root, file)
                print(f"  Parsing: {file_path}")
                try:
                    usn_modules.append(parser.parse_to_usn(file_path))
                except Exception as e:
                    print(f"    ERROR: Could not parse {file_path}. Reason: {e}")
    
    if py_files_found == 0:
        print("No Python files found in the specified directory.")
        # 生成空报告
        reporter = Reporter([])
        md_path = os.path.join(project_path, "report.md")
        json_path = os.path.join(project_path, "report.json")
        reporter.to_markdown(md_path)
        reporter.to_json(json_path)
        print(f"Empty reports generated: {md_path}, {json_path}")
        return
    
    print(f"Parsed {len(usn_modules)} files successfully.")

    # 2. 构建图谱
    print("\n--- Phase 2: Building Code Knowledge Graph (CKG) ---")
    try:
        builder = GraphBuilder(usn_modules)
        ckg = builder.build()
        print(f"CKG built with {ckg.number_of_nodes()} nodes and {ckg.number_of_edges()} edges.")
    except Exception as e:
        print(f"ERROR in graph building: {e}")
        return

    output_graph_path = os.path.join(project_path, "code_knowledge_graph.graphml")
    try:
        nx.write_graphml(ckg, output_graph_path)
        print(f"Knowledge graph exported to {output_graph_path}")
    except Exception as e:
        print(f"ERROR exporting knowledge graph: {e}")

    # 3. 分析和富化
    print("\n--- Phase 3: Analyzing graph with metrics ---")
    try:
        analyzer = GraphAnalyzer(ckg)
        enriched_ckg = analyzer.enrich_with_metrics()
        print("Graph enriched with PageRank, Betweenness, and Degree Centrality.")
    except Exception as e:
        print(f"ERROR in graph analysis: {e}")
        return

    # 4. 运行规则引擎
    print("\n--- Phase 4: Running rule engine ---")
    try:
        engine = RuleEngine(enriched_ckg, usn_modules)
        findings = engine.run()
        print(f"Rule engine finished. Total issues found: {len(findings)}")
    except Exception as e:
        print(f"ERROR in rule engine: {e}")
        return

    # 5. 生成报告
    print("\n--- Phase 5: Generating reports ---")
    reporter = Reporter(findings)
    md_path = os.path.join(project_path, "report.md")
    json_path = os.path.join(project_path, "report.json")
    reporter.to_markdown(md_path)
    reporter.to_json(json_path)
    print(f"Analysis complete. Reports generated: {md_path}, {json_path}")
    print(f"Knowledge graph file: {output_graph_path}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        TARGET_PROJECT_PATH = sys.argv[1]
        if not os.path.isdir(TARGET_PROJECT_PATH):
            print(f"Error: Provided path '{TARGET_PROJECT_PATH}' is not a valid directory.")
            sys.exit(1)
    else:
        # 默认使用当前目录
        TARGET_PROJECT_PATH = "."
        print("No project path provided. Analyzing the current directory '.'")
        
    analyze_project(TARGET_PROJECT_PATH)