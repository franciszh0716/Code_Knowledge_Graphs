import os
from pathlib import Path
from tree_sitter import Language, Parser
from tree_sitter_language_pack import get_language, get_parser
from typing import List, Dict, Optional
from collections import deque

from structures import (
    USN_Module, USN_Function, USN_Call, USN_Class, USN_Import, USN_Parameter, Location
)

class CodeParser:
    def __init__(self, language_name: str = 'python'):
        self.language = get_language(language_name)
        self.parser = get_parser(language_name)
        self.queries = self._load_queries()

    def _load_queries(self) -> Dict[str, any]:
        query_path = Path(__file__).parent / "queries" / "python.scm"
        with open(query_path, 'r') as f:
            scm_content = f.read()
        
        # Semicolons are used for comments in .scm files but cause errors in the query parser
        # Only remove full-line comments that start with ';'
        scm_content_no_comments = "\n".join(
            line for line in scm_content.splitlines() if not line.strip().startswith(';')
        )
        return self.language.query(scm_content_no_comments)

    def _get_node_text(self, node) -> str:
        return node.text.decode('utf8')

    def _parse_parameters(self, param_node) -> List[USN_Parameter]:
        params = []
        if param_node:
            for child in param_node.children:
                if child.type == 'identifier':
                    params.append(USN_Parameter(name=self._get_node_text(child)))
                elif child.type == 'typed_parameter':
                    name_node = child.child_by_field_name('name')
                    type_node = child.child_by_field_name('type')
                    if name_node:
                        params.append(USN_Parameter(
                            name=self._get_node_text(name_node),
                            param_type=self._get_node_text(type_node) if type_node else None
                        ))
                elif child.type == 'default_parameter':
                    name_node = child.child_by_field_name('name')
                    value_node = child.child_by_field_name('value')
                    if name_node:
                        params.append(USN_Parameter(
                            name=self._get_node_text(name_node),
                            default_value=self._get_node_text(value_node) if value_node else None
                        ))
                # 可以添加更多类型，如 typed_default_parameter 等
        return params

    def _parse_calls(self, body_node) -> List[USN_Call]:
        calls = []
        captures = self.queries.captures(body_node)  # 只针对 body_node
        for node, tag in captures:
            if tag == 'call.expression':
                callee_node = node.child_by_field_name('function')
                if callee_node:
                    callee_name_node = callee_node.children[-1] if callee_node.children else callee_node
                    calls.append(USN_Call(
                        callee_name=self._get_node_text(callee_name_node),
                        location=callee_node.start_point,
                        full_callee_text=self._get_node_text(callee_node)
                    ))
        return calls

    def _calculate_complexity(self, body_node) -> int:
        complexity = 1
        branch_nodes = ['if_statement', 'for_statement', 'while_statement', 'try_statement', 'except_clause']
        cursor = body_node.walk()
        
        nodes_to_visit = deque([body_node])
        while nodes_to_visit:
            node = nodes_to_visit.popleft()
            if node.type in branch_nodes:
                complexity += 1
            nodes_to_visit.extend(node.children)
            
        return complexity

    def _is_descendant(self, node, ancestor) -> bool:
        # check whether `node` is a descendant of `ancestor`
        cur = node
        while cur:
            if cur == ancestor:
                return True
            cur = cur.parent
        return False

    def parse_to_usn(self, file_path: str) -> USN_Module:
        # normalize filepath to avoid inconsistencies downstream
        norm_path = os.path.normpath(file_path)
        try:
            with open(file_path, 'rb') as f:
                source_code = f.read()
            
            tree = self.parser.parse(source_code)
            root_node = tree.root_node
            module = USN_Module(filepath=norm_path)

            captures = self.queries.captures(root_node)

            for node, tag in captures:
                if tag == 'import.statement':
                    module_name_node = node.child_by_field_name('name')
                    if module_name_node:
                        module.imports.append(USN_Import(module=self._get_node_text(module_name_node)))
                
                elif tag == 'import.from_statement':
                    module_name_node = node.child_by_field_name('module_name')
                    symbols = []
                    # find import.symbol captures that are descendants of this from-statement node
                    for sym_node, sym_tag in captures:
                        if sym_tag == 'import.symbol' and self._is_descendant(sym_node, node):
                            symbols.append(self._get_node_text(sym_node))
                    if module_name_node:
                        module.imports.append(USN_Import(
                            module=self._get_node_text(module_name_node),
                            symbols=symbols,
                            is_from_import=True
                        ))

                elif tag == 'function.definition':
                    name_node = node.child_by_field_name('name')
                    params_node = node.child_by_field_name('parameters')
                    body_node = node.child_by_field_name('body')
                    if name_node and body_node:
                        usn_func = USN_Function(
                            name=self._get_node_text(name_node),
                            parameters=self._parse_parameters(params_node),
                            start_point=node.start_point,
                            end_point=node.end_point,
                            body_calls=self._parse_calls(body_node),
                            cyclomatic_complexity=self._calculate_complexity(body_node)
                        )
                        # Check if it is a method or a standalone function
                        if node.parent and node.parent.type == 'block' and node.parent.parent and node.parent.parent.type == 'class_definition':
                            continue  # Methods are handled within class parsing
                        else:
                            module.functions.append(usn_func)

                elif tag == 'class.definition':
                    name_node = node.child_by_field_name('name')
                    superclasses_node = node.child_by_field_name('superclasses')
                    body_node = node.child_by_field_name('body')
                    if name_node and body_node:
                        parents = []
                        if superclasses_node:
                            parents = [self._get_node_text(n) for n in superclasses_node.children if n.type == 'identifier']
                        
                        methods = []
                        method_captures = self.queries.captures(body_node)
                        for method_node, method_tag in method_captures:
                            if method_tag == 'function.definition':
                                meth_name_node = method_node.child_by_field_name('name')
                                meth_params_node = method_node.child_by_field_name('parameters')
                                meth_body_node = method_node.child_by_field_name('body')
                                if meth_name_node and meth_body_node:
                                    methods.append(USN_Function(
                                        name=self._get_node_text(meth_name_node),
                                        parameters=self._parse_parameters(meth_params_node),
                                        start_point=method_node.start_point,
                                        end_point=method_node.end_point,
                                        body_calls=self._parse_calls(meth_body_node),
                                        cyclomatic_complexity=self._calculate_complexity(meth_body_node)
                                    ))
                        
                        usn_class = USN_Class(
                            name=self._get_node_text(name_node),
                            parent_classes=parents,
                            methods=methods,
                            start_point=node.start_point,
                            end_point=node.end_point,
                        )
                        module.classes.append(usn_class)

            return module
        except Exception as e:
            # add context to help debugging
            raise RuntimeError(f"Failed to parse '{file_path}': {e}") from e