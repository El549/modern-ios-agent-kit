#!/usr/bin/env python3
"""Interactive initializer and updater for modern-ios-agent-kit."""

from __future__ import annotations

import argparse
import json
import os
import re
import select
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Any

try:
    import termios
    import tty
except ImportError:  # Non-POSIX fallback
    termios = None  # type: ignore[assignment]
    tty = None  # type: ignore[assignment]

START_MARKER = "<!-- modern-ios-agent-kit:start -->"
END_MARKER = "<!-- modern-ios-agent-kit:end -->"
CONFIG_REL_PATH = Path(".agents/.ios-kit.json")
EXCLUDE_START = "# >>> modern-ios-agent-kit (auto-managed)"
EXCLUDE_END = "# <<< modern-ios-agent-kit"

HARNESS_KEYS = {
    "1": "standard",
    "2": "claude",
    "3": "cursor",
    "4": "bundled",
}

DEFAULT_CONFIG: dict[str, Any] = {
    "lang": "zh",
    "platform": "ios",
    "min_ios": "26",
    "harnesses": ["standard", "bundled"],
    "ui_mode": "swiftui",
    "architecture": "none",
    "testing": "swift-testing",
    "mcp_mode": "adaptive",
    "export_xcode_skills": True,
    "git_mode": "local",
}


def supports_color() -> bool:
    return sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def c(text: str, code: str) -> str:
    if not supports_color():
        return text
    return f"\033[{code}m{text}\033[0m"


def detect_deployment_target(project_dir: Path) -> str | None:
    """Best-effort detection of IPHONEOS_DEPLOYMENT_TARGET or Package.swift iOS platform."""
    candidates: list[Path] = []
    for root, dirs, files in os.walk(project_dir):
        # Skip heavy / hidden directories
        dirs[:] = [
            d
            for d in dirs
            if d not in {".git", ".build", "DerivedData", "Pods", "node_modules", ".agents"}
            and not d.endswith(".xcworkspace")
        ]
        depth = len(Path(root).relative_to(project_dir).parts)
        if depth > 4:
            dirs[:] = []
            continue
        if "project.pbxproj" in files:
            candidates.append(Path(root) / "project.pbxproj")
        if "Package.swift" in files:
            candidates.append(Path(root) / "Package.swift")

    versions: list[tuple[int, int, str]] = []
    pbx_re = re.compile(r"IPHONEOS_DEPLOYMENT_TARGET\s*=\s*\"?(\d+)(?:\.(\d+))?\"?;")
    spm_re = re.compile(r"\.iOS\(\.v(\d+)(?:_(\d+))?\)")

    for path in candidates:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        pattern = pbx_re if path.name == "project.pbxproj" else spm_re
        for m in pattern.finditer(text):
            major = int(m.group(1))
            minor = int(m.group(2) or 0)
            label = f"{major}.{minor}" if minor else str(major)
            versions.append((major, minor, label))

    if not versions:
        return None
    # Use the minimum declared target across targets
    versions.sort()
    return versions[0][2]


def find_git_dir(project_dir: Path) -> Path | None:
    """Locate .git directory for project_dir (supports standard repo and worktree)."""
    cur = project_dir.resolve()
    while True:
        dot_git = cur / ".git"
        if dot_git.is_dir():
            return dot_git
        if dot_git.is_file():
            content = dot_git.read_text(encoding="utf-8", errors="ignore").strip()
            if content.startswith("gitdir:"):
                rel = content.split(":", 1)[1].strip()
                resolved = (cur / rel).resolve()
                return resolved if resolved.is_dir() else None
        if cur.parent == cur:
            return None
        cur = cur.parent


def can_use_tui() -> bool:
    return (
        termios is not None
        and tty is not None
        and sys.stdin.isatty()
        and sys.stdout.isatty()
    )


def display_width(text: str) -> int:
    width = 0
    for ch in text:
        if unicodedata.combining(ch):
            continue
        width += 2 if unicodedata.east_asian_width(ch) in {"W", "F"} else 1
    return width


def truncate_display(text: str, max_width: int) -> str:
    if max_width <= 3 or display_width(text) <= max_width:
        return text
    out: list[str] = []
    used = 0
    limit = max_width - 1
    for ch in text:
        w = 0 if unicodedata.combining(ch) else (2 if unicodedata.east_asian_width(ch) in {"W", "F"} else 1)
        if used + w > limit:
            break
        out.append(ch)
        used += w
    return "".join(out) + "…"


def read_key(fd: int) -> str:
    """Read a single logical keypress in raw/cbreak terminal mode."""
    b = os.read(fd, 1)
    if not b:
        return "CANCEL"
    if b in {b"\x03", b"\x04"}:  # Ctrl+C / Ctrl+D
        return "CANCEL"
    if b in {b"\r", b"\n"}:
        return "ENTER"
    if b == b" ":
        return "SPACE"
    if b in {b"k", b"K"}:
        return "UP"
    if b in {b"j", b"J"}:
        return "DOWN"
    if b in {b"a", b"A"}:
        return "TOGGLE_ALL"
    if b in {b"q", b"Q"}:
        return "CANCEL"
    if b == b"\x1b":
        # Check whether an ANSI arrow sequence follows within 30ms
        rlist, _, _ = select.select([fd], [], [], 0.03)
        if not rlist:
            return "CANCEL"
        b2 = os.read(fd, 1)
        if b2 in {b"[", b"O"}:
            rlist2, _, _ = select.select([fd], [], [], 0.03)
            if rlist2:
                b3 = os.read(fd, 1)
                if b3 == b"A":
                    return "UP"
                if b3 == b"B":
                    return "DOWN"
                if b3 == b"C":
                    return "DOWN"
                if b3 == b"D":
                    return "UP"
        return "OTHER"
    return "OTHER"


def enter_menu_mode(fd: int) -> None:
    """Disable echo, canonical buffering, and ISIG while preserving output newline handling."""
    attrs = termios.tcgetattr(fd)  # type: ignore[union-attr]
    attrs[3] &= ~(termios.ECHO | termios.ICANON | termios.ISIG)  # type: ignore[union-attr]
    attrs[6][termios.VMIN] = 1  # type: ignore[union-attr]
    attrs[6][termios.VTIME] = 0  # type: ignore[union-attr]
    termios.tcsetattr(fd, termios.TCSADRAIN, attrs)  # type: ignore[union-attr]


def _tui_select(
    title: str,
    options: list[tuple[str, str]],
    default_index: int,
) -> str:
    fd = sys.stdin.fileno()
    old_attrs = termios.tcgetattr(fd)  # type: ignore[union-attr]
    idx = max(0, min(default_index - 1, len(options) - 1))
    rendered_lines = 0

    def render() -> None:
        nonlocal rendered_lines
        cols = shutil.get_terminal_size((80, 24)).columns
        if rendered_lines > 0:
            sys.stdout.write(f"\033[{rendered_lines}A\r\033[J")
        lines: list[str] = []
        header = truncate_display(f"◆ {title}  (↑/↓ 选择 · Enter 确认)", cols - 1)
        lines.append(c(header, "1;36"))
        for i, (_, label) in enumerate(options):
            suffix = " (默认)" if i == default_index - 1 else ""
            raw_text = truncate_display(f"  ❯ {label}{suffix}", cols - 1)
            if i == idx:
                lines.append(c(raw_text, "1;32"))
            else:
                plain = truncate_display(f"    {label}{suffix}", cols - 1)
                lines.append(c(plain, "90") if suffix else plain)
        sys.stdout.write("\n".join(lines) + "\n")
        sys.stdout.flush()
        rendered_lines = len(lines)

    sys.stdout.write("\033[?25l")
    sys.stdout.flush()
    try:
        enter_menu_mode(fd)
        render()
        while True:
            key = read_key(fd)
            if key == "UP":
                idx = (idx - 1) % len(options)
                render()
            elif key == "DOWN":
                idx = (idx + 1) % len(options)
                render()
            elif key == "ENTER":
                chosen_key, chosen_label = options[idx]
                cols = shutil.get_terminal_size((80, 24)).columns
                sys.stdout.write(f"\033[{rendered_lines}A\r\033[J")
                avail = max(10, cols - 1 - display_width(f"✔ {title} "))
                label_short = truncate_display(chosen_label, avail)
                sys.stdout.write(c("✔ ", "1;32") + c(f"{title} ", "1") + c(label_short, "36") + "\n")
                sys.stdout.flush()
                return chosen_key
            elif key == "CANCEL":
                sys.stdout.write(f"\033[{rendered_lines}A\r\033[J")
                sys.stdout.flush()
                raise KeyboardInterrupt
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_attrs)  # type: ignore[union-attr]
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()


def _tui_multi_select(
    title: str,
    options: list[tuple[str, str]],
    default_indices: list[int],
    locked_keys: set[str] | None = None,
) -> list[str]:
    fd = sys.stdin.fileno()
    old_attrs = termios.tcgetattr(fd)  # type: ignore[union-attr]
    locked = locked_keys or set()
    selected = {options[i - 1][0] for i in default_indices if 1 <= i <= len(options)} | locked
    idx = 0
    rendered_lines = 0

    def render() -> None:
        nonlocal rendered_lines
        cols = shutil.get_terminal_size((80, 24)).columns
        if rendered_lines > 0:
            sys.stdout.write(f"\033[{rendered_lines}A\r\033[J")
        lines: list[str] = []
        header = truncate_display(
            f"◆ {title}  (↑/↓ 移动 · Space 勾选 · a 全选 · Enter 确认)",
            cols - 1,
        )
        lines.append(c(header, "1;36"))
        for i, (key, label) in enumerate(options):
            is_sel = key in selected
            pointer = "❯" if i == idx else " "
            box = "◉" if is_sel else "◯"
            tag = " [必选]" if key in locked else ""
            row = truncate_display(f"  {pointer} {box} {label}{tag}", cols - 1)
            if i == idx:
                lines.append(c(row, "1;32" if is_sel else "1;33"))
            elif is_sel:
                lines.append(c(row, "32"))
            else:
                lines.append(c(row, "90"))
        sys.stdout.write("\n".join(lines) + "\n")
        sys.stdout.flush()
        rendered_lines = len(lines)

    sys.stdout.write("\033[?25l")
    sys.stdout.flush()
    try:
        enter_menu_mode(fd)
        render()
        while True:
            key = read_key(fd)
            if key == "UP":
                idx = (idx - 1) % len(options)
                render()
            elif key == "DOWN":
                idx = (idx + 1) % len(options)
                render()
            elif key == "SPACE":
                opt_key = options[idx][0]
                if opt_key not in locked:
                    if opt_key in selected:
                        selected.remove(opt_key)
                    else:
                        selected.add(opt_key)
                render()
            elif key == "TOGGLE_ALL":
                all_keys = {k for k, _ in options}
                if selected == all_keys:
                    selected = set(locked)
                else:
                    selected = all_keys
                render()
            elif key == "ENTER":
                result = [k for k, _ in options if k in selected]
                labels = [lbl.split("（", 1)[0].split(" (", 1)[0] for k, lbl in options if k in selected]
                cols = shutil.get_terminal_size((80, 24)).columns
                sys.stdout.write(f"\033[{rendered_lines}A\r\033[J")
                joined = truncate_display(", ".join(labels), max(10, cols - display_width(f"✔ {title} ") - 2))
                sys.stdout.write(c("✔ ", "1;32") + c(f"{title} ", "1") + c(joined, "36") + "\n")
                sys.stdout.flush()
                return result
            elif key == "CANCEL":
                sys.stdout.write(f"\033[{rendered_lines}A\r\033[J")
                sys.stdout.flush()
                raise KeyboardInterrupt
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_attrs)  # type: ignore[union-attr]
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()


def prompt_choice(
    title: str,
    options: list[tuple[str, str]],
    default_index: int,
) -> str:
    if can_use_tui():
        return _tui_select(title, options, default_index)
    print()
    print(c(title, "1;36"))
    for idx, (_, label) in enumerate(options, start=1):
        marker = c(" (默认)", "32") if idx == default_index else ""
        print(f"  {idx}) {label}{marker}")
    while True:
        raw = input(c(f"请选择 [默认 {default_index}]: ", "33")).strip()
        if not raw:
            return options[default_index - 1][0]
        if raw.isdigit():
            num = int(raw)
            if 1 <= num <= len(options):
                return options[num - 1][0]
        print(c(f"请输入 1 到 {len(options)} 之间的数字。", "31"))


def prompt_multi_choice(
    title: str,
    options: list[tuple[str, str]],
    default_indices: list[int],
    locked_keys: set[str] | None = None,
) -> list[str]:
    if can_use_tui():
        return _tui_multi_select(title, options, default_indices, locked_keys=locked_keys)
    print()
    print(c(title, "1;36"))
    for idx, (_, label) in enumerate(options, start=1):
        marker = c(" (默认已选)", "32") if idx in default_indices else ""
        print(f"  {idx}) {label}{marker}")
    default_str = ",".join(str(i) for i in default_indices)
    while True:
        raw = input(
            c(f"多选请用逗号分隔，输入 all 全选 [默认 {default_str}]: ", "33")
        ).strip()
        if not raw:
            chosen = default_indices
        elif raw.lower() == "all":
            chosen = list(range(1, len(options) + 1))
        else:
            parts = [p.strip() for p in raw.replace("，", ",").split(",") if p.strip()]
            if not parts or not all(p.isdigit() and 1 <= int(p) <= len(options) for p in parts):
                print(c("格式无效，请输入如 1,2,4 或 all。", "31"))
                continue
            chosen = sorted(set(int(p) for p in parts))
        result = [options[i - 1][0] for i in chosen]
        for lk in locked_keys or set():
            if lk not in result:
                result.insert(0, lk)
        return result


def prompt_yes_no(
    title: str,
    default: bool = True,
    yes_label: str = "是",
    no_label: str = "否",
) -> bool:
    choice = prompt_choice(
        title,
        [("yes", yes_label), ("no", no_label)],
        1 if default else 2,
    )
    return choice == "yes"


def has_xcode_agent_export() -> bool:
    if shutil.which("xcrun") is None:
        return False
    try:
        proc = subprocess.run(
            ["xcrun", "agent", "--help"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=5,
            check=False,
        )
        return proc.returncode == 0 and "skills" in (proc.stdout + proc.stderr)
    except (OSError, subprocess.SubprocessError):
        return False


def run_interactive_wizard(
    project_dir: Path,
    existing: dict[str, Any] | None,
) -> dict[str, Any]:
    base = dict(DEFAULT_CONFIG)
    if existing:
        base.update(existing)

    detected_ios = detect_deployment_target(project_dir)
    print(c("\n=== Modern iOS Agent Kit 初始化向导 ===", "1;35"))
    print(c(f"目标目录: {project_dir}", "90"))
    if detected_ios:
        print(c(f"已探测到工程最低部署版本: iOS {detected_ios}", "32"))
    print()

    # 1. Language (default: zh)
    lang_opts = [("zh", "中文"), ("en", "English")]
    lang_def = 1 if base.get("lang", "zh") == "zh" else 2
    lang = prompt_choice("1. 规范正文语言:", lang_opts, lang_def)

    # 2. Platform & Minimum OS (default: iOS 26+)
    plat_opts = [
        ("ios", "仅 iOS"),
        ("multiplatform", "Apple 全平台 (iOS / macOS / iPadOS / visionOS)"),
    ]
    plat_def = 1 if base.get("platform", "ios") == "ios" else 2
    platform = prompt_choice("2. 目标平台:", plat_opts, plat_def)

    os_opts = [
        ("26", "iOS 26+ (Liquid Glass / 最新原生体验)"),
        ("27", "iOS 27+ (前沿 SDK)"),
        ("18", "iOS 18+ (Swift 6 / Xcode 16+ 同步目录 / @Entry)"),
        ("17", "iOS 17+ (@Observable / PhaseAnimator / SwiftData)"),
    ]
    if detected_ios and detected_ios.split(".")[0] not in {"17", "18", "26", "27"}:
        os_opts.append((detected_ios, f"iOS {detected_ios}+ (来自工程探测)"))

    target_default_key = base.get("min_ios", "26")
    os_def = next(
        (i for i, (k, _) in enumerate(os_opts, start=1) if k == target_default_key),
        1,
    )
    min_ios = prompt_choice("3. 最低系统版本:", os_opts, os_def)

    # 3. Harnesses
    harness_opts = [
        ("standard", "Antigravity / Codex / OpenCode (AGENTS.md + .agents/skills/)"),
        ("claude", "Claude Code (CLAUDE.md + .claude/skills/)"),
        ("cursor", "Cursor (.cursor/rules/modern-ios.mdc)"),
        ("bundled", "DeepSeek / 轻量或网页 Harness (单文件汇总)"),
    ]
    saved_harnesses = set(base.get("harnesses", ["standard", "bundled"]))
    h_def = [i for i, (k, _) in enumerate(harness_opts, start=1) if k in saved_harnesses] or [1, 4]
    harnesses = prompt_multi_choice(
        "4. 适用 AI / Harness:",
        harness_opts,
        h_def,
        locked_keys={"standard"},
    )

    # 4. Stack preferences
    ui_opts = [
        ("swiftui", "纯 SwiftUI（禁止新写 UIKit，特殊能力用 Representable）"),
        ("hybrid", "SwiftUI + UIKit 渐进迁移（新页面优先 SwiftUI）"),
    ]
    ui_def = 1 if base.get("ui_mode", "swiftui") == "swiftui" else 2
    ui_mode = prompt_choice("5. UI 框架范围:", ui_opts, ui_def)

    arch_opts = [
        ("none", "不强行限定架构（只锁响应式、动画、并发与工程红线）"),
        ("mv", "SwiftUI 原生 MV（@Observable Service + 轻 View）"),
        ("mvvm", "MVVM（@MainActor @Observable ViewModel 分层）"),
    ]
    arch_def = next(
        (i for i, (k, _) in enumerate(arch_opts, start=1) if k == base.get("architecture", "none")),
        1,
    )
    architecture = prompt_choice("6. 架构风格:", arch_opts, arch_def)

    test_opts = [
        ("swift-testing", "Swift Testing（import Testing / @Test / #expect）"),
        ("xctest", "XCTest（兼容旧测试套）"),
    ]
    test_def = 1 if base.get("testing", "swift-testing") == "swift-testing" else 2
    testing = prompt_choice("7. 单元测试框架:", test_opts, test_def)

    # 5. Xcode MCP + Official Xcode skills
    mcp_opts = [
        ("adaptive", "能力自适应（有 MCP 必用，无 MCP 降级但仍守红线）"),
        ("strict", "严格强制 Xcode MCP（构建/测试/预览/配置全走 MCP）"),
    ]
    mcp_def = 1 if base.get("mcp_mode", "adaptive") == "adaptive" else 2
    mcp_mode = prompt_choice("8. Xcode MCP 策略:", mcp_opts, mcp_def)

    xcode_export_available = has_xcode_agent_export()
    if xcode_export_available:
        export_xcode_skills = prompt_yes_no(
            "9. 导出本机 Xcode 官方 Agent Skills:",
            default=bool(base.get("export_xcode_skills", True)),
            yes_label="是（现场导出合并进 .agents/skills/）",
            no_label="否（仅同步开源规范 Skills）",
        )
    else:
        print(c("• 9. 未检测到 xcrun agent skills export，自动跳过官方导出", "90"))
        export_xcode_skills = False

    # 6. Git tracking
    git_opts = [
        ("local", "仅本机生效（写入 .git/info/exclude，不脏 git status）"),
        ("track", "纳入 Git 追踪（提交进仓库与团队共享）"),
    ]
    git_def = 1 if base.get("git_mode", "local") == "local" else 2
    git_mode = prompt_choice("10. Git 追踪方式:", git_opts, git_def)

    return {
        "lang": lang,
        "platform": platform,
        "min_ios": min_ios,
        "harnesses": harnesses,
        "ui_mode": ui_mode,
        "architecture": architecture,
        "testing": testing,
        "mcp_mode": mcp_mode,
        "export_xcode_skills": export_xcode_skills,
        "git_mode": git_mode,
    }


def render_agents_md(kit_root: Path, cfg: dict[str, Any], exported_apple_skills: list[str]) -> str:
    lang = cfg["lang"]
    tmpl_path = kit_root / "templates" / lang / "AGENTS.md.tmpl"
    template = tmpl_path.read_text(encoding="utf-8")

    is_zh = lang == "zh"
    platform_summary = (
        ("iOS" if cfg["platform"] == "ios" else "Apple 全平台 (iOS / macOS / iPadOS / visionOS)")
        if is_zh
        else ("iOS" if cfg["platform"] == "ios" else "Apple Multiplatform (iOS / macOS / iPadOS / visionOS)")
    )
    min_os = f"iOS {cfg['min_ios']}+"

    if is_zh:
        mcp_rule = (
            "所有构建、测试、预览、文件增删、Info/Entitlements 修改**一律强制使用 `xcode` MCP 工具**（`BuildProject`、`RunAllTests`、`RenderPreview`、`AddInfoPlist`、`UpdateTargetBuildSetting`、`XcodeWrite`），禁止直接调用终端 `xcodebuild`。"
            if cfg["mcp_mode"] == "strict"
            else "只要当前会话挂载了 `xcode` MCP 工具，构建、测试、预览、读写工程文件及改 Info/Entitlements **必须优先使用 Xcode MCP**（`BuildProject`、`RunAllTests`、`RenderPreview`、`AddInfoPlist`、`XcodeWrite`）；仅当当前 Harness 未挂载 Xcode MCP 时允许降级走终端命令，但仍严禁手改 `project.pbxproj` 或滥建 `Info.plist`。"
        )
        ui_rule = (
            "纯 SwiftUI 优先。禁止新写 UIKit 视图控制器，仅当系统确无 SwiftUI 原生能力时允许用最小化 `UIViewRepresentable` 封装。"
            if cfg["ui_mode"] == "swiftui"
            else "SwiftUI + UIKit 渐进迁移。新页面与新组件一律用现代 SwiftUI 编写；存量 UIKit 页面按现代 Scene 生命周期和并发规范维护，不引入老式阻塞写法。"
        )
        arch_map = {
            "none": "不强行限定顶层目录架构，但必须严格遵守 `@Observable` 单向数据流、细粒度 Subview 拆分与无副作用 `body`。",
            "mv": "采用 SwiftUI 原生 MV 模式：用 `@MainActor @Observable` Service/Store 持有领域状态，通过 `@Environment` 注入，避免为每个简单页面机械套壳空壳 ViewModel。",
            "mvvm": "采用现代 MVVM 模式：ViewModel 统一使用 `@MainActor @Observable final class`，View 仅负责声明式渲染与事件转发。",
        }
        test_rule = (
            "新增单元测试一律使用 Swift Testing（`import Testing`、`@Test`、`@Suite`、`#expect`、`#require`），禁止新写老式 `XCTestCase` 单元测试（UI 自动化除外）。"
            if cfg["testing"] == "swift-testing"
            else "遵循现有 XCTest 测试体系，异步测试使用 `async throws` 而非老式 `XCTestExpectation` 回调样板。"
        )
        apple_note = ""
        if exported_apple_skills:
            items = "、".join(f"`{name}`" for name in exported_apple_skills)
            apple_note = (
                f"\n> **本机 Xcode 官方内置 Skills 已同步**（位于 `.agents/skills/`）：{items}。"
                "涉及最新 SDK API 变更或官方专项能力时，请优先查阅对应官方 Skill。\n"
            )
    else:
        mcp_rule = (
            "All builds, tests, previews, file operations, and Info/Entitlement edits **MUST use `xcode` MCP tools** (`BuildProject`, `RunAllTests`, `RenderPreview`, `AddInfoPlist`, `UpdateTargetBuildSetting`, `XcodeWrite`). Raw shell `xcodebuild` is forbidden."
            if cfg["mcp_mode"] == "strict"
            else "Whenever `xcode` MCP tools are available, **always prefer them** (`BuildProject`, `RunAllTests`, `RenderPreview`, `AddInfoPlist`, `XcodeWrite`) over shell `xcodebuild`. Fall back to CLI commands only in harnesses without Xcode MCP, while still never hand-editing `project.pbxproj` or creating unnecessary standalone `Info.plist` files."
        )
        ui_rule = (
            "Pure SwiftUI-first. Do not introduce new UIKit view controllers; wrap UIKit via minimal `UIViewRepresentable` only when SwiftUI lacks a native API."
            if cfg["ui_mode"] == "swiftui"
            else "SwiftUI + UIKit incremental modernization. Build all new screens in modern SwiftUI while maintaining legacy UIKit cleanly."
        )
        arch_map = {
            "none": "No rigid folder architecture mandated, but enforce `@Observable` unidirectional data flow, fine-grained subviews, and pure `View.body`.",
            "mv": "SwiftUI-native MV pattern: inject `@MainActor @Observable` domain stores/services via `@Environment`; avoid boilerplate one-to-one ViewModels.",
            "mvvm": "Modern MVVM: implement ViewModels as `@MainActor @Observable final class` with declarative views forwarding intents.",
        }
        test_rule = (
            "Write all new unit tests using Swift Testing (`import Testing`, `@Test`, `@Suite`, `#expect`, `#require`). Reserve `XCTest` for UI automation only."
            if cfg["testing"] == "swift-testing"
            else "Follow existing XCTest suites, using `async throws` test methods instead of legacy `XCTestExpectation` boilerplate."
        )
        apple_note = ""
        if exported_apple_skills:
            items = ", ".join(f"`{name}`" for name in exported_apple_skills)
            apple_note = (
                f"\n> **Local Apple Xcode Official Skills Synced** (under `.agents/skills/`): {items}. "
                "Consult them whenever using new SDK APIs or Xcode-specific workflows.\n"
            )

    replacements = {
        "{{PLATFORM_SUMMARY}}": platform_summary,
        "{{MIN_OS}}": min_os,
        "{{MCP_RULE}}": mcp_rule,
        "{{UI_MODE_RULE}}": ui_rule,
        "{{ARCH_RULE}}": arch_map[cfg["architecture"]],
        "{{TEST_RULE}}": test_rule,
        "{{XCODE_OFFICIAL_SKILLS_NOTE}}": apple_note,
    }
    rendered = template
    for key, val in replacements.items():
        rendered = rendered.replace(key, val)
    return rendered.strip() + "\n"


def upsert_managed_markdown(path: Path, managed_block: str) -> None:
    """Preserve user's custom notes in AGENTS.md while updating our managed block."""
    if not path.exists():
        path.write_text(managed_block, encoding="utf-8")
        return

    existing = path.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    if pattern.search(existing):
        updated = pattern.sub(managed_block.strip(), existing, count=1)
        path.write_text(updated, encoding="utf-8")
    else:
        # Prepend managed block cleanly above existing project notes
        sep = "\n\n---\n\n" if existing.strip() else ""
        path.write_text(managed_block.strip() + sep + existing.lstrip(), encoding="utf-8")


def sync_skills(kit_root: Path, target_skills_dir: Path, lang: str) -> list[str]:
    source_skills_dir = kit_root / "skills" / lang
    target_skills_dir.mkdir(parents=True, exist_ok=True)
    synced: list[str] = []
    for skill_dir in sorted(source_skills_dir.iterdir()):
        if not skill_dir.is_dir() or not (skill_dir / "SKILL.md").exists():
            continue
        dest = target_skills_dir / skill_dir.name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(skill_dir, dest)
        synced.append(skill_dir.name)
    return synced


def export_xcode_official_skills(target_skills_dir: Path) -> list[str]:
    """Export built-in Apple Xcode skills on the local machine and flatten into target_skills_dir."""
    exported: list[str] = []
    with tempfile.TemporaryDirectory(prefix="xcode-skills-") as tmp:
        tmp_path = Path(tmp)
        try:
            proc = subprocess.run(
                ["xcrun", "agent", "skills", "export", "--replace-existing", str(tmp_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=15,
                check=False,
            )
        except subprocess.TimeoutExpired:
            print(
                c(
                    "⚠ Xcode 官方 Skills 导出超时（15s）。请确认 Xcode 27 已打开且允许外部 Agent 工具，"
                    "之后可重新运行在线命令加 --update 补齐。",
                    "33",
                )
            )
            return []
        except OSError as exc:
            print(c(f"⚠ 无法执行 xcrun agent skills export: {exc}", "33"))
            return []

        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout).strip()
            print(c(f"⚠ Xcode 官方 Skills 导出未成功（已跳过）: {err}", "33"))
            return []

        # Discover every exported directory containing SKILL.md
        for skill_md in sorted(tmp_path.rglob("SKILL.md")):
            skill_folder = skill_md.parent
            name = skill_folder.name
            dest = target_skills_dir / name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(skill_folder, dest)
            exported.append(name)

    return exported


def build_bundled_prompt(agents_md: str, skills_dir: Path, synced_skills: list[str]) -> str:
    """Create a single-file bundle for DeepSeek / web chats / harnesses without skill auto-discovery."""
    parts = [
        "# Modern iOS Agent Rules (Single-File Bundle)",
        "",
        agents_md.strip(),
        "",
        "---",
        "",
        "# Bundled Core Skills Reference",
        "",
    ]
    for skill_name in synced_skills:
        skill_md = skills_dir / skill_name / "SKILL.md"
        if not skill_md.exists():
            continue
        raw = skill_md.read_text(encoding="utf-8")
        # Strip YAML frontmatter for cleaner single-file prompt consumption
        body = re.sub(r"^---\n.*?\n---\n+", "", raw, count=1, flags=re.DOTALL)
        parts.append(body.strip())
        parts.append("\n---\n")
    return "\n".join(parts).strip() + "\n"


def update_git_exclude(project_dir: Path, entries: list[str], enable_exclude: bool) -> bool:
    git_dir = find_git_dir(project_dir)
    if not git_dir:
        return False
    info_dir = git_dir / "info"
    info_dir.mkdir(parents=True, exist_ok=True)
    exclude_file = info_dir / "exclude"

    existing = exclude_file.read_text(encoding="utf-8") if exclude_file.exists() else ""
    block_re = re.compile(
        r"\n?" + re.escape(EXCLUDE_START) + r".*?" + re.escape(EXCLUDE_END) + r"\n?",
        re.DOTALL,
    )
    cleaned = block_re.sub("\n", existing).rstrip()

    if not enable_exclude:
        exclude_file.write_text((cleaned + "\n") if cleaned else "", encoding="utf-8")
        return True

    lines = [EXCLUDE_START, *sorted(set(entries)), EXCLUDE_END]
    new_content = (cleaned + "\n\n" if cleaned else "") + "\n".join(lines) + "\n"
    exclude_file.write_text(new_content, encoding="utf-8")
    return True


def pull_kit_repo(kit_root: Path) -> None:
    if not (kit_root / ".git").exists():
        return
    print(c("正在更新本地 modern-ios-agent-kit 仓库...", "36"))
    proc = subprocess.run(
        ["git", "-C", str(kit_root), "pull", "--ff-only"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    if proc.returncode == 0:
        print(c("✓ 仓库已是最新。", "32"))
    else:
        print(c(f"⚠ 自动 git pull 跳过: {(proc.stderr or proc.stdout).strip()}", "33"))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="ios-agent-init",
        description="初始化或更新当前项目的现代 iOS AI Agent 规范与 Skills",
    )
    parser.add_argument("--kit-root", required=True, help=argparse.SUPPRESS)
    parser.add_argument("--dir", default=".", help="目标项目目录（默认当前目录）")
    parser.add_argument("-y", "--yes", action="store_true", help="非交互模式，直接使用默认值或命令行参数")
    parser.add_argument("--update", action="store_true", help="拉取最新规范并按已保存配置刷新当前项目")
    parser.add_argument("--reconfigure", action="store_true", help="忽略已保存配置，重新运行交互向导")
    parser.add_argument("--lang", choices=["zh", "en"], help="覆盖规范语言")
    parser.add_argument("--platform", choices=["ios", "multiplatform"], help="覆盖目标平台")
    parser.add_argument("--min-ios", help="覆盖最低 iOS 版本（如 26, 27, 18, 17）")
    parser.add_argument("--harnesses", help="逗号分隔的 harness 编号或名称（如 1,2,3,4 或 standard,claude,cursor,bundled）")
    parser.add_argument("--ui-mode", choices=["swiftui", "hybrid"], help="覆盖 UI 框架模式")
    parser.add_argument("--arch", choices=["none", "mv", "mvvm"], help="覆盖架构风格")
    parser.add_argument("--testing", choices=["swift-testing", "xctest"], help="覆盖单元测试框架")
    parser.add_argument("--mcp-mode", choices=["adaptive", "strict"], help="覆盖 Xcode MCP 策略")
    parser.add_argument("--no-xcode-export", action="store_true", help="跳过导出本机 Xcode 官方 Skills")
    parser.add_argument("--track", action="store_true", help="纳入 Git 追踪（不写入 .git/info/exclude）")
    return parser.parse_args()


def parse_harness_arg(raw: str) -> list[str]:
    valid_names = set(HARNESS_KEYS.values())
    items: list[str] = []
    for token in raw.replace("，", ",").split(","):
        t = token.strip().lower()
        if not t:
            continue
        if t == "all":
            return ["standard", "claude", "cursor", "bundled"]
        if t in HARNESS_KEYS:
            items.append(HARNESS_KEYS[t])
        elif t in valid_names:
            items.append(t)
    if "standard" not in items:
        items.insert(0, "standard")
    return list(dict.fromkeys(items))


def main() -> int:
    args = parse_args()
    kit_root = Path(args.kit_root).resolve()
    project_dir = Path(args.dir).resolve()

    if args.update:
        pull_kit_repo(kit_root)

    config_path = project_dir / CONFIG_REL_PATH
    saved_config: dict[str, Any] | None = None
    if config_path.exists():
        try:
            saved_config = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            saved_config = None

    # Decide configuration source
    if args.yes or (args.update and saved_config and not args.reconfigure):
        cfg = dict(DEFAULT_CONFIG)
        if saved_config:
            cfg.update(saved_config)
    elif saved_config and not args.reconfigure and sys.stdin.isatty():
        print(c("\n检测到当前目录已配置过 modern-ios-agent-kit。\n", "36"))
        reuse = prompt_yes_no(
            "配置模式:",
            default=True,
            yes_label="沿用上次配置直接刷新",
            no_label="重新走一遍向导修改选项",
        )
        cfg = dict(DEFAULT_CONFIG, **saved_config) if reuse else run_interactive_wizard(project_dir, saved_config)
    elif sys.stdin.isatty():
        cfg = run_interactive_wizard(project_dir, saved_config)
    else:
        cfg = dict(DEFAULT_CONFIG)
        if saved_config:
            cfg.update(saved_config)

    # Apply explicit CLI overrides
    if args.lang:
        cfg["lang"] = args.lang
    if args.platform:
        cfg["platform"] = args.platform
    if args.min_ios:
        cfg["min_ios"] = args.min_ios
    if args.harnesses:
        cfg["harnesses"] = parse_harness_arg(args.harnesses)
    if args.ui_mode:
        cfg["ui_mode"] = args.ui_mode
    if args.arch:
        cfg["architecture"] = args.arch
    if args.testing:
        cfg["testing"] = args.testing
    if args.mcp_mode:
        cfg["mcp_mode"] = args.mcp_mode
    if args.no_xcode_export:
        cfg["export_xcode_skills"] = False
    if args.track:
        cfg["git_mode"] = "track"

    # 1. Sync open-source skills
    agents_skills_dir = project_dir / ".agents" / "skills"
    synced_skills = sync_skills(kit_root, agents_skills_dir, cfg["lang"])

    # 2. Optionally export Apple's built-in Xcode official skills locally
    exported_apple_skills: list[str] = []
    if cfg.get("export_xcode_skills") and has_xcode_agent_export():
        print(c("正在从本机 Xcode 导出官方 Agent Skills...", "36"))
        exported_apple_skills = export_xcode_official_skills(agents_skills_dir)

    # 3. Render & write AGENTS.md
    agents_md_content = render_agents_md(kit_root, cfg, exported_apple_skills)
    upsert_managed_markdown(project_dir / "AGENTS.md", agents_md_content)

    generated_paths: list[str] = ["AGENTS.md", ".agents/"]

    # 4. Harness-specific adapters
    harnesses = set(cfg.get("harnesses", ["standard"]))

    if "claude" in harnesses:
        claude_block = (
            f"{START_MARKER}\n"
            "# Claude Code Entry\n\n"
            "@AGENTS.md\n\n"
            "Detailed iOS skills are available in `.agents/skills/` and `.claude/skills/`.\n"
            f"{END_MARKER}\n"
        )
        upsert_managed_markdown(project_dir / "CLAUDE.md", claude_block)
        claude_skills_dir = project_dir / ".claude" / "skills"
        sync_skills(kit_root, claude_skills_dir, cfg["lang"])
        for apple_skill in exported_apple_skills:
            src = agents_skills_dir / apple_skill
            dst = claude_skills_dir / apple_skill
            if src.exists():
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
        generated_paths.extend(["CLAUDE.md", ".claude/skills/"])

    if "cursor" in harnesses:
        cursor_rule_path = project_dir / ".cursor" / "rules" / "modern-ios.mdc"
        cursor_rule_path.parent.mkdir(parents=True, exist_ok=True)
        mdc = (
            "---\n"
            "description: Modern Apple / iOS / SwiftUI / Swift 6 engineering standards\n"
            "alwaysApply: true\n"
            "---\n\n"
            + agents_md_content
        )
        cursor_rule_path.write_text(mdc, encoding="utf-8")
        generated_paths.append(".cursor/rules/modern-ios.mdc")

    if "bundled" in harnesses:
        bundled_path = project_dir / ".agents" / "ios-rules-bundled.md"
        bundled_path.write_text(
            build_bundled_prompt(agents_md_content, agents_skills_dir, synced_skills),
            encoding="utf-8",
        )

    # 5. Save project kit config for idempotent --update
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # 6. Configure Git exclude
    git_updated = update_git_exclude(
        project_dir,
        generated_paths,
        enable_exclude=(cfg["git_mode"] == "local"),
    )

    # Summary
    print(c("\n✅ Modern iOS Agent 规范初始化完成！", "1;32"))
    print(f"  • 语言 / 目标  : {cfg['lang']} | {cfg['platform']} | iOS {cfg['min_ios']}+")
    print(f"  • 已同步 Skills: {', '.join(synced_skills)}")
    if exported_apple_skills:
        print(f"  • Xcode 官方   : {', '.join(exported_apple_skills)}")
    print(f"  • 生成入口文件 : {', '.join(generated_paths)}")
    if "bundled" in harnesses:
        print("  • 单文件汇总   : .agents/ios-rules-bundled.md (适合 DeepSeek / 网页 AI)")
    if git_updated:
        mode_text = "已写入 .git/info/exclude（本地隐藏，不脏 git status）" if cfg["git_mode"] == "local" else "已开启 Git 追踪（可提交给团队共享）"
        print(f"  • Git 策略     : {mode_text}")
    else:
        print("  • Git 策略     : 当前目录非 Git 仓库（跳过 .git/info/exclude）")
    print(
        c(
            "\n提示: 以后更新规范，在项目根目录重新执行 GitHub 命令并追加 `--update` 即可按本次选项无痛刷新：\n"
            "  curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/run.sh | bash -s -- --update\n",
            "90",
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print(c("\n已取消，未修改任何文件。", "33"))
        raise SystemExit(130)
