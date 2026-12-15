# sus-py 项目状态

**最后核对**: 2026-12-15

## 当前状态

`sus-py` 的核心功能已经实现并可用：

- `src/sus_py/analyzer.py`：基于 AST 的安全分析器，匹配危险导入与危险调用；
  支持 `import x as y`、`from x import y [as z]` 及别名后的调用解析。
- `src/sus_py/rules.py`：strict / moderate（默认）/ loose 三档规则。
- `src/sus_py/reporter.py`：纯文本安全报告（行号、类型、名称、级别、原因）。
- `src/sus_py/cli.py`、`__main__.py`：Typer CLI（`sus <file>`）。
- `tests/`：单元与 CLI 集成测试。

运行测试：

```bash
PYTHONPATH=src pytest
```

## 已知限制

- 不跟踪变量取值（例如 `cmd = 'rm -rf /'; os.system(cmd)`）。
- 默认（moderate）模式不检测动态导入（例如 `__import__('os')`）；`--strict` 会检测。
- 不跟踪作用域，也不做跨函数的调用图分析。
- 无配置文件支持（设计如此）。

## 说明

`docs/plans/` 中的设计/实现文档记录了历史计划，可能与当前实现不完全同步；
行为以源码和 `README.md` 为准。
