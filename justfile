# ipush 本地开发任务。
#
# 工具链（uv / just / prek 等）通过 mise 安装；提交前钩子见 prek.toml。
# 注意：test-integration 会向真实平台发送消息，凭据取自 .env。
#       跳过确认须把 --yes 放在配方名之前（just --yes test-integration），放在其后会被当作 pytest 的参数。

# 参数以位置参数（"$@"）传给配方，含空格的参数不会被拆开
set positional-arguments

# 默认：列出全部任务
default:
    @just --list

# ---- 环境 ----

# 安装依赖并创建虚拟环境（首次使用或 uv.lock 变更后）
[group('env')]
@install:
    uv sync

# 更新依赖锁文件并同步（可附带参数，例如：just update --upgrade）
[group('env')]
@update *args:
    uv lock "$@"
    uv sync

# 安装提交前钩子到 .git/hooks（首次克隆后执行一次）
[group('env')]
@hooks-install:
    prek install

# ---- 测试 ----

# 离线测试：不联网、不向任何平台发送（可附带参数，例如：just test tests/test_bark.py -k title）
[group('test')]
@test *args:
    uv run python -m pytest -m "not integration" "$@"

# 集成测试：向真实平台发送消息，凭据取自 .env（可附带参数，例如：just test-integration -k bark）
[confirm("集成测试会向真实平台发送消息，继续？")]
[group('test')]
test-integration *args:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -f .env ]; then
        set -a; . ./.env; set +a
    else
        echo "未找到 .env，集成测试将全部跳过" >&2
    fi
    uv run python -m pytest -m integration "$@"

# ---- 检查（不修改文件；会修改文件的是 fix 与 prek）----

# 静态检查、格式检查与离线测试
[group('check')]
@check:
    uv run ruff check . --no-fix
    uv run ruff format --check .
    uv run python -m pytest -m "not integration"

# 自动修复可修复的问题并格式化
[group('check')]
@fix:
    uv run ruff check . --fix
    uv run ruff format .

# 运行全部提交前钩子，作用于全部文件（可附带参数，例如：just prek --files justfile）
[group('check')]
@prek *args:
    prek run -a "$@"

# ---- 文档 ----

# 校验 README 与文档站各页面的 Python 示例可在假传输层下执行（可附带参数）
[group('docs')]
@docs-test *args:
    uv run python -m pytest tests/test_docs.py "$@"

# 构建文档站到 site/（可附带参数，例如：just docs-build --strict）
[group('docs')]
@docs-build *args:
    zensical build --clean "$@"

# 本地预览文档站，默认 http://localhost:8000（可附带参数，例如：just docs-serve --dev-addr 127.0.0.1:8001）
[group('docs')]
@docs-serve *args:
    zensical serve "$@"

# ---- 构建 ----

# 构建发行包到 dist/
[group('build')]
@build:
    uv build

# 清理构建产物与缓存（不动 .venv/ 与 .git/）
[group('build')]
clean:
    #!/usr/bin/env bash
    set -euo pipefail
    rm -rf dist build .pytest_cache .ruff_cache
    find . -name __pycache__ -type d -not -path './.venv/*' -not -path './.git/*' -prune -exec rm -rf {} +
    find . -name '*.egg-info' -type d -not -path './.venv/*' -not -path './.git/*' -prune -exec rm -rf {} +
