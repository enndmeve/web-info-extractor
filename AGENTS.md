# 网页信息提取工具开发指引

## 目标

用户在命令行输入一个网页 URL，程序输出网页标题、去重后的链接总数和绝对 URL 列表。通过 `uv run web-info-extractor <URL>` 调用，保持输出简洁。

## 工具与目录

- 使用 Python 3.11 和 uv。在项目根目录运行命令，用 `uv add` 管理运行依赖，用 `uv add --dev` 管理开发依赖。依赖变化时一并提交 `pyproject.toml` 和 `uv.lock`。
- `src/web_info_extractor/__init__.py` 中的 `main()` 解析命令行参数、输出结果并处理请求异常。
- `src/web_info_extractor/extractor.py` 中的 `WebInfoExtractor.extract()` 使用 requests 获取网页，默认超时为 10 秒。检查 HTTP 状态后，把 HTML 和重定向后的地址交给 `parse_html()`。该函数使用 BeautifulSoup 解析内容，返回 `PageInfo`，不发起网络请求。
- `tests/test_extractor.py` 覆盖解析、请求和命令行行为。`pyproject.toml` 声明依赖、入口和 Ruff 规则，`.pre-commit-config.yaml` 定义提交前检查。

新克隆仓库后，在项目根目录执行以下命令。Git Hook 只需为每个本地副本安装一次。

```shell
uv sync --locked
uv run pre-commit install
```

## 行为与代码规范

- 标题缺失时返回空字符串。相对链接按页面地址补全，只保留有效的 HTTP 和 HTTPS 地址。转换后按首次出现顺序去重，以最终列表长度计数。
- 无有效链接时返回空列表和 0。请求失败时向标准错误输出可读提示，命令以状态码 1 退出。
- 使用四空格缩进、清晰的英文命名和类型注解，行宽 88。核心业务代码争取控制在 100 行左右，原则上不超过 150 行。

## 离线测试与覆盖率

修改行为时同步更新断言，检查标题、链接顺序和数量。用 pytest 的 monkeypatch 禁止真实网络发送，用 Mock 模拟重定向、HTTP 错误和超时。命令行失败用例还要检查标准错误和退出码。

```shell
uv run pytest --cov=web_info_extractor --cov-branch --cov-report=term-missing --cov-report=json
```

全部测试必须通过。业务代码的**语句覆盖率须达到 100%，分支覆盖率须达到至少 50%**。分别用 `coverage.json` 中 `totals` 的以下计数核算：

- 语句覆盖率 = `covered_lines / num_statements`。
- 分支覆盖率 = `covered_branches / num_branches`。

对未覆盖分支，查看对应文件的 `missing_branches`，记录代码位置、触发条件和未覆盖原因。禁止用排除配置或无效断言凑覆盖率。

## Ruff 与提交前检查

Ruff 使用 88 字符行宽，启用 `E4`、`E7`、`E9`、`F`。提交前在仓库根目录执行：

```shell
uv run ruff check .
uv run ruff format --check .
uv run pre-commit run --all-files
```

两个本地 Hook 在每次提交时检查整个项目，只检查、不自动改写文件。格式检查失败时，用 `uv run ruff format <文件路径>` 处理相关文件，核对差异后重新暂存并复查。Hook 不运行 pytest，须单独执行上面的测试命令。

## Coding Agent 工作方式

- 修改前先阅读现有代码和 Git 状态。只改当前阶段需要的文件，保留用户已有改动。
- 修改后依次运行测试、核对两项覆盖率、执行质量检查。入口或命令变化时更新 README 和本指引。记录实际命令和结果，说明尚未验证的部分。
- 用 `git diff --cached` 复核提交范围。检查失败时修复原因并重试，不跳过 Hook。
- 不提交凭据、虚拟环境或本地缓存。不得改写或补造已完成阶段的提交历史。
