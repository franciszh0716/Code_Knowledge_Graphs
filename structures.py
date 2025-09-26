from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Any, Dict

# 位置信息 (行, 列)
Location = Tuple[int, int]

@dataclass
class USN_Call:
    callee_name: str
    location: Location
    full_callee_text: str  # e.g., "np.mean" or "self.calculate"

@dataclass
class USN_Parameter:
    name: str
    param_type: Optional[str] = None
    default_value: Optional[str] = None

@dataclass
class USN_Function:
    name: str
    parameters: List[USN_Parameter]
    start_point: Location
    end_point: Location
    body_calls: List[USN_Call] = field(default_factory=list)
    cyclomatic_complexity: int = 1

@dataclass
class USN_Class:
    name: str
    parent_classes: List[str]
    start_point: Location
    end_point: Location
    methods: List[USN_Function] = field(default_factory=list)

@dataclass
class USN_Import:
    module: str
    symbols: List[str] = field(default_factory=list)
    is_from_import: bool = False

@dataclass
class USN_Module:
    filepath: str
    imports: List[USN_Import] = field(default_factory=list)
    functions: List[USN_Function] = field(default_factory=list)
    classes: List[USN_Class] = field(default_factory=list)

@dataclass
class Finding:
    type: str
    message: str
    filepath: str
    start_line: int
    severity: str # 'High', 'Medium', 'Low'
    context: Dict[str, Any] = field(default_factory=dict)