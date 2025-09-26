import networkx as nx
from typing import List
from structures import USN_Module, Finding

class Rule:
    def __init__(self, ckg: nx.MultiDiGraph, usn_modules: List[USN_Module]):
        self.ckg = ckg
        self.usn_modules = usn_modules
    
    def check(self) -> List[Finding]:
        raise NotImplementedError

class CircularDependencyRule(Rule):
    """Finds circular dependencies between modules based on IMPORTS edges."""
    def check(self) -> List[Finding]:
        findings = []
        module_graph = nx.DiGraph()
        for u, v, data in self.ckg.edges(data=True):
            if data.get("type") == "IMPORTS":
                # Get just the file paths for a cleaner report
                u_path = self.ckg.nodes[u].get('filepath')
                v_path = self.ckg.nodes[v].get('filepath')
                if u_path and v_path:
                    module_graph.add_edge(u_path, v_path)
        
        for cycle in nx.simple_cycles(module_graph):
            cycle_str = ' -> '.join(cycle) + f" -> {cycle[0]}"
            findings.append(Finding(
                type="CircularDependency",
                message=f"Module circular dependency found: {cycle_str}",
                filepath=', '.join(cycle),  # Report all paths in filepath
                start_line=1,
                severity="High"
            ))
        return findings

class HighComplexityRule(Rule):
    """Finds functions with high cyclomatic complexity, prioritized by PageRank."""
    COMPLEXITY_THRESHOLD = 10
    
    def check(self) -> List[Finding]:
        findings = []
        for module in self.usn_modules:
            for func in module.functions + [method for cls in module.classes for method in cls.methods]:
                if func.cyclomatic_complexity > self.COMPLEXITY_THRESHOLD:
                    # More robust node_id lookup: match name and start line
                    node_id = next((nid for nid, data in self.ckg.nodes(data=True) 
                                    if data.get('type') == 'Function' 
                                    and data.get('name').endswith(func.name)  # Handle qualified
                                    and data.get('start') == func.start_point[0]), None)
                    pagerank = self.ckg.nodes.get(node_id, {}).get('pagerank', 0)
                    
                    findings.append(Finding(
                        type="HighComplexityFunction",
                        message=f"Function '{func.name}' has high cyclomatic complexity ({func.cyclomatic_complexity}).",
                        filepath=module.filepath,
                        start_line=func.start_point[0] + 1,
                        severity="Medium" if pagerank < 0.1 else "High",
                        context={
                            "complexity": func.cyclomatic_complexity,
                            "pagerank": round(pagerank, 4)
                        }
                    ))
        return findings

class RuleEngine:
    def __init__(self, ckg: nx.MultiDiGraph, usn_modules: List[USN_Module]):
        self.ckg = ckg
        self.usn_modules = usn_modules
        self.rules = [
            CircularDependencyRule(ckg, usn_modules),
            HighComplexityRule(ckg, usn_modules)
        ]
    
    def run(self) -> List[Finding]:
        all_findings = []
        print("Running rule engine...")
        for rule in self.rules:
            findings = rule.check()
            if findings:
                print(f"  Found {len(findings)} issues from rule: {rule.__class__.__name__}")
                all_findings.extend(findings)
        return all_findings