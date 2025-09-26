import json
from typing import List
from structures import Finding

class Reporter:
    def __init__(self, findings: List[Finding]):
        self.findings = findings

    def to_json(self, output_path: str):
        findings_dict = [finding.__dict__ for finding in self.findings]
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(findings_dict, f, indent=2, ensure_ascii=False)

    def to_markdown(self, output_path: str):
        severity_order = {'High': 0, 'Medium': 1, 'Low': 2, 'Info': 3}
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("# Code Analysis Report\n\n")
            
            if not self.findings:
                f.write("No issues found. Great job!\n")
                return

            sorted_findings = sorted(self.findings, key=lambda x: severity_order.get(x.severity, 99))
            
            for finding in sorted_findings:
                f.write(f"## [{finding.severity}] {finding.type}\n\n")
                f.write(f"- **Message:** {finding.message}\n")
                f.write(f"- **Location:** `{finding.filepath}:{finding.start_line}`\n")
                if finding.context:
                    f.write("- **Context:**\n")
                    for key, value in finding.context.items():
                        f.write(f"  - `{key}`: {value}\n")
                f.write("\n---\n")