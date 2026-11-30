#!/usr/bin/env bash
set -euo pipefail

# Zero-install runner for modern-ios-agent-kit.
# Always fetches the latest standards directly from GitHub into a temporary
# directory, runs the wizard for the current project, and cleans up on exit.
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/run.sh | bash
#   curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/run.sh | bash -s -- --update
#   curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/run.sh | bash -s -- --yes

REPO_SLUG="${IOS_AGENT_KIT_SLUG:-El549/modern-ios-agent-kit}"
REF="${IOS_AGENT_KIT_REF:-main}"
TARBALL_URL="https://github.com/${REPO_SLUG}/archive/refs/heads/${REF}.tar.gz"

if ! command -v python3 >/dev/null 2>&1; then
  echo "错误: 需要 macOS/系统自带的 python3 才能运行向导。" >&2
  exit 1
fi

if ! command -v curl >/dev/null 2>&1; then
  echo "错误: 需要 curl 才能从 GitHub 拉取最新规范。" >&2
  exit 1
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/modern-ios-agent-kit.XXXXXX")"
cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT INT TERM

echo "正在从 GitHub (${REPO_SLUG}@${REF}) 拉取最新规范..."
if ! curl -fsSL "$TARBALL_URL" | tar -xz -C "$TMP_DIR"; then
  echo "错误: 无法下载 ${TARBALL_URL}，请检查网络连接或仓库权限。" >&2
  exit 1
fi

KIT_ROOT="$(find "$TMP_DIR" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
if [ -z "$KIT_ROOT" ] || [ ! -f "$KIT_ROOT/bin/lib/init.py" ]; then
  echo "错误: 解压后的规范包结构不完整。" >&2
  exit 1
fi

# When invoked via `curl ... | bash`, stdin is the pipe rather than the terminal.
# Re-attach /dev/tty so interactive prompts work seamlessly unless --yes is passed.
NEEDS_TTY=1
for arg in "$@"; do
  if [ "$arg" = "-y" ] || [ "$arg" = "--yes" ] || [ "$arg" = "-h" ] || [ "$arg" = "--help" ]; then
    NEEDS_TTY=0
    break
  fi
done

if [ "$NEEDS_TTY" -eq 1 ] && [ ! -t 0 ] && [ -r /dev/tty ]; then
  python3 "$KIT_ROOT/bin/lib/init.py" --kit-root "$KIT_ROOT" "$@" < /dev/tty
else
  python3 "$KIT_ROOT/bin/lib/init.py" --kit-root "$KIT_ROOT" "$@"
fi
