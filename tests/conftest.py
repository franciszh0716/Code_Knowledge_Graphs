import sys
import os
from pathlib import Path

# Ensure repository root is in sys.path for imports like `from parser import CodeParser`
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
