import os
from typing import Optional, Dict


def get_output_paths(project_path: str, output_dir: Optional[str] = None) -> Dict[str, str]:
    """
    Build and ensure the unified output directory for all generated artifacts.

    Semantics:
    - If output_dir is None: use a default subfolder within the analyzed project path: <project_path>/ckg_output
    - If output_dir is provided:
      * If it's an absolute path, use it directly
      * If it's a relative path, treat it as relative to the analyzed project path
    The function ensures the directory exists (mkdir -p behavior).

    Returns a dict with keys: output_dir, graphml_path, md_path, json_path.
    """
    if output_dir is None:
        out_dir = os.path.join(project_path, "ckg_output")
    else:
        # If absolute, use as is; if relative, join with project_path
        out_dir = output_dir if os.path.isabs(output_dir) else os.path.join(project_path, output_dir)

    os.makedirs(out_dir, exist_ok=True)

    paths = {
        "output_dir": out_dir,
        "graphml_path": os.path.join(out_dir, "code_knowledge_graph.graphml"),
        "md_path": os.path.join(out_dir, "report.md"),
        "json_path": os.path.join(out_dir, "report.json"),
    }
    return paths
