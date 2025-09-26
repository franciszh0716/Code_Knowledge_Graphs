# 测试与运行说明

本项目提供单元测试与集成测试，覆盖解析器（parser）、图构建器（graph_builder）、报告生成器（reporter）以及端到端管道。

运行环境
- Python 3.11
- 依赖见 `requirements.txt`

安装依赖

```bash
pip install -r Code_Knowledge_Graphs/requirements.txt
```

运行分析（示例）

```bash
python Code_Knowledge_Graphs/main.py Code_Knowledge_Graphs
# 输出文件位于目标目录：
# - Code_Knowledge_Graphs/code_knowledge_graph.graphml
# - Code_Knowledge_Graphs/report.md
# - Code_Knowledge_Graphs/report.json
```

运行测试

```bash
pytest -q Code_Knowledge_Graphs/tests
```

测试内容摘要
- 单元测试：
  - 解析器可正确提取函数、类、方法与调用信息
  - 图构建器能创建非空节点与边，并包含 CONTAINS 等关系
  - 报告生成器能输出 Markdown 与 JSON，并按严重级别排序
- 集成测试：
  - simple_repo：端到端生成非空图与报告
  - nested_repo：跨文件 from-import 解析与 IMPORTS 边校验
  - empty_repo：无 Python 文件时生成空报告（无图）

常见问题
- `tree_sitter_language_pack` 版本与 `tree_sitter` 有兼容性约束，已在 requirements 中锁定为兼容版本。如需升级请同步升级二者并验证 API 行为（尤其是 Query.captures 返回类型）。
