import networkx as nx
from typing import List, Dict
from structures import USN_Module, USN_Call
import os

class GraphBuilder:
    def __init__(self, usn_modules: List[USN_Module]):
        self.usn_modules = usn_modules
        self.ckg = nx.MultiDiGraph()
        self.symbol_map = self._build_symbol_map()

    def _normalize_path(self, p: str) -> str:
        return os.path.normpath(p).replace(os.sep, '/')

    def _build_symbol_map(self) -> Dict[str, str]:
        """Create a map from qualified symbol name to its full node ID for resolution."""
        s_map = {}
        for module in self.usn_modules:
            norm_path = self._normalize_path(module.filepath)
            qual_prefix = f"{norm_path}::"
            for func in module.functions:
                func_id = self._create_node_id(norm_path, func_name=func.name)
                s_map[qual_prefix + func.name] = func_id
                s_map[f"{norm_path}::{func.name}"] = func_id
                s_map[func.name] = func_id  # fallback unqualified
            for cls in module.classes:
                cls_id = self._create_node_id(norm_path, class_name=cls.name)
                s_map[qual_prefix + cls.name] = cls_id
                s_map[cls.name] = cls_id
                for method in cls.methods:
                    meth_id = self._create_node_id(norm_path, class_name=cls.name, func_name=method.name)
                    s_map[qual_prefix + f"{cls.name}.{method.name}"] = meth_id
                    s_map[f"{cls.name}.{method.name}"] = meth_id
                    s_map[f"{method.name}"] = meth_id  # last-resort (may collide)
        return s_map

    def _create_node_id(self, filepath, class_name=None, func_name=None):
        # filepath should already be normalized (forward slashes)
        parts = [f"file:{filepath}"]
        if class_name:
            parts.append(f"class:{class_name}")
        if func_name:
            parts.append(f"func:{func_name}")
        return "::".join(parts)

    def build(self) -> nx.MultiDiGraph:
        self._create_nodes()
        self._create_edges()
        return self.ckg

    def _create_nodes(self):
        for module in self.usn_modules:
            norm_path = self._normalize_path(module.filepath)
            module_id = self._create_node_id(norm_path)
            self.ckg.add_node(module_id, type='Module', filepath=norm_path, language='Python')

            for func in module.functions:
                func_id = self._create_node_id(norm_path, func_name=func.name)
                self.ckg.add_node(func_id,
                                  type='Function',
                                  name=func.name,
                                  start=int(func.start_point[0]) if hasattr(func, 'start_point') else None,
                                  end=int(func.end_point[0]) if hasattr(func, 'end_point') else None,
                                  filepath=norm_path)
                self.ckg.add_edge(module_id, func_id, type='CONTAINS')

            for cls in module.classes:
                cls_id = self._create_node_id(norm_path, class_name=cls.name)
                self.ckg.add_node(cls_id,
                                  type='Class',
                                  name=cls.name,
                                  start=int(cls.start_point[0]) if hasattr(cls, 'start_point') else None,
                                  end=int(cls.end_point[0]) if hasattr(cls, 'end_point') else None,
                                  filepath=norm_path)
                self.ckg.add_edge(module_id, cls_id, type='CONTAINS')
                
                for parent in cls.parent_classes:
                    parent_qual = f"{norm_path}::{parent}"  # assume local first
                    parent_id = self.symbol_map.get(parent_qual) or self.symbol_map.get(parent)
                    if parent_id:
                        self.ckg.add_edge(cls_id, parent_id, type='INHERITS_FROM')

                for method in cls.methods:
                    method_id = self._create_node_id(norm_path, class_name=cls.name, func_name=method.name)
                    self.ckg.add_node(method_id,
                                      type='Function',
                                      name=method.name,
                                      class_name=cls.name,
                                      start=int(method.start_point[0]) if hasattr(method, 'start_point') else None,
                                      end=int(method.end_point[0]) if hasattr(method, 'end_point') else None,
                                      filepath=norm_path)
                    self.ckg.add_edge(cls_id, method_id, type='CONTAINS')

    def _create_edges(self):
        """Create CALLS and IMPORTS edges using a more robust symbol resolution."""
        for module in self.usn_modules:
            norm_path = self._normalize_path(module.filepath)
            module_id = self._create_node_id(norm_path)
            
            # Create IMPORTS edges
            for imp in module.imports:
                # check if module is internal by searching usn_modules (match suffix)
                target_module_path = os.path.normpath(imp.module.replace('.', os.sep) + '.py')
                target_module = next((m for m in self.usn_modules if os.path.normpath(m.filepath).endswith(target_module_path)), None)
                if target_module:
                    target_id = self._create_node_id(self._normalize_path(target_module.filepath))
                    self.ckg.add_edge(module_id, target_id, type='IMPORTS')
                # For external, add external node when referenced in calls

            # Create CALLS edges for functions in module
            for func in module.functions:
                caller_id = self._create_node_id(self._normalize_path(module.filepath), func_name=func.name)
                self._resolve_and_add_calls(caller_id, func.body_calls, module)

            # Create CALLS edges for methods in classes
            for cls in module.classes:
                for method in cls.methods:
                    caller_id = self._create_node_id(self._normalize_path(module.filepath), class_name=cls.name, func_name=method.name)
                    self._resolve_and_add_calls(caller_id, method.body_calls, module)

    def _resolve_and_add_calls(self, caller_id: str, calls: List[USN_Call], module: USN_Module):
        """Improved symbol resolution for calls, with fallback strategies and external nodes."""
        norm_mod_path = self._normalize_path(module.filepath)
        for call in calls:
            callee_id = None
            # 1. Direct symbol_map lookup with module-qualified name
            qual_name = f"{norm_mod_path}::{call.callee_name}"
            callee_id = self.symbol_map.get(qual_name)

            # 2. Full callee text mapping (if symbol_map captured it)
            if not callee_id:
                callee_id = self.symbol_map.get(call.full_callee_text)

            # 3. Import-based external resolution
            if not callee_id:
                for imp in module.imports:
                    # if call appears qualified with imported module prefix
                    if call.full_callee_text.startswith(imp.module + ".") or call.callee_name.startswith(imp.module + "."):
                        ext_name = call.full_callee_text.replace(imp.module + '.', '')
                        ext_id = f"external::{imp.module}::{ext_name}"
                        if ext_id not in self.ckg:
                            self.ckg.add_node(ext_id, type='ExternalFunction', name=ext_name, module=imp.module)
                        callee_id = ext_id
                        break

            # 4. Fallback: match nodes in graph by filepath + name + optionally start line
            if not callee_id:
                for node, data in self.ckg.nodes(data=True):
                    if data.get('filepath') == norm_mod_path and data.get('name') == call.callee_name:
                        # if call location line matches function start, prefer that
                        if data.get('start') is None or data.get('start') == call.location[0]:
                            callee_id = node
                            break

            # 5. Final last-resort: symbol_map by unqualified name
            if not callee_id:
                callee_id = self.symbol_map.get(call.callee_name)

            if callee_id:
                # ensure caller and callee nodes exist (caller may be defined in same pass)
                if caller_id not in self.ckg:
                    self.ckg.add_node(caller_id, type='Function', filepath=norm_mod_path)
                self.ckg.add_edge(caller_id, callee_id, type='CALLS', line=int(call.location[0]) if call.location else None)