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
# 输出文件默认位于统一目录：
# - Code_Knowledge_Graphs/ckg_output/code_knowledge_graph.graphml
# - Code_Knowledge_Graphs/ckg_output/report.md
# - Code_Knowledge_Graphs/ckg_output/report.json
```

## 统一输出目录与配置

- 默认输出目录：`ckg_output`（位于被分析项目路径下）。
- 可通过 CLI 指定输出目录：

```bash
python Code_Knowledge_Graphs/main.py Code_Knowledge_Graphs --output-dir my_outputs
# 若提供相对路径，则相对于被分析项目路径解析：
# - Code_Knowledge_Graphs/my_outputs/code_knowledge_graph.graphml
# - Code_Knowledge_Graphs/my_outputs/report.md
# - Code_Knowledge_Graphs/my_outputs/report.json

# 也可提供绝对路径（将直接使用该目录）：
python Code_Knowledge_Graphs/main.py Code_Knowledge_Graphs --output-dir /tmp/ckg_out
```

- 测试用例已验证：默认与自定义输出目录均能生成非空图与报告。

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

## 一键运行测试

提供跨平台的一键测试脚本，统一从仓库根目录（Code_Knowledge_Graphs）执行。

- Unix/macOS：
  - 运行：`bash scripts/run_tests.sh`
  - 可选参数：
    - `--recreate-venv` 重新创建 `.venv`
    - `--no-venv` 跳过虚拟环境（直接使用系统 Python）
- Windows：
  - 运行：`scripts\run_tests.bat`
  - 可选参数：与 Unix/macOS 相同
- Makefile：
  - 运行：`make test`
  - 行为：优先调用 `scripts/run_tests.sh`；不可用时回退到 `python -m pytest -q Code_Knowledge_Graphs/tests`（若该路径不可用将继续尝试 `tests`）

说明
- Python 版本：建议使用 Python 3.11（与现有依赖和测试已验证匹配）。
- 虚拟环境：脚本默认在仓库根创建或使用 `.venv`；如需强制重建，使用 `--recreate-venv`；如不希望使用 venv，传入 `--no-venv`。
- 依赖安装：脚本自动执行 `pip install -r requirements.txt`。
- 测试路径：脚本会优先使用本仓库内 `tests` 目录；也兼容工作区根路径风格 `Code_Knowledge_Graphs/tests`。
