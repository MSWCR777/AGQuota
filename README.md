# AGQuota · Antigravity 额度岛

在屏幕上方查看 Antigravity 各模型组的 **5 小时和 7 天剩余额度**。点击胶囊查看本地重置时间、切换模型组或手动刷新。窗口隐藏时暂停轮询，显示时每 45 秒查询一次。

| 平台 | 实现 | 当前验证 |
| --- | --- | --- |
| macOS 13+ | SwiftUI / AppKit | 原版源码，本地编译与临时签名校验通过 |
| Windows 10/11 | Python / PySide6 | 实验版，解析测试通过，待真机验证 |

## 使用前

安装并登录 Antigravity CLI。在终端运行 `agy usage --json`，确认返回包含 `command.data.groups` 和各组的 `buckets`。此项目读取 Antigravity 的用量，无法显示独立 Gemini App 的额度。查询由本机 CLI 执行，组件没有自己的后端。报告问题时请勿附上原始账户数据。

## macOS

安装 Xcode 命令行工具后，在仓库根目录运行

```sh
cd macOS
zsh build.sh
open AGQuota.app
```

产物适用于构建机器的 CPU 架构，使用临时签名，未经 Apple 公证。构建会替换当前目录的 AGQuota.app。若已运行同名应用，请先退出旧版。打开 Antigravity 窗口后查看屏幕顶部，拖动胶囊调整位置。找不到 CLI 时会显示演示数据。

## Windows

使用 Python 3.12，在 PowerShell 中运行

```powershell
cd windows
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe island.py --always
```

首次用 `--always` 强制显示。去掉该参数后，仅检测到有标题、未最小化的 Antigravity.exe 窗口时显示，暂未区分虚拟桌面。右键拖动胶囊移动。找不到 CLI 时可在启动前设置 `$env:AGY_PATH` 为可信 agy.exe 的完整路径。退出时正在进行的查询可能需要最多 45 秒结束。

打包命令如下。请保留整个 dist/AGQuota 目录，运行其中的 AGQuota.exe。

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --windowed --onedir --name AGQuota island.py
```

## GitHub 构建

自动构建尚未启用。仓库维护者可将 `ci/build.yml` 移至 `.github/workflows/build.yml` 并推送。启用后，Actions 中的 Build AGQuota 会分别构建两端并保存工作流产物。构建无需登录个人账户。发布前请在两端核对 CLI 数值、刷新、拖动、窗口隐藏与退出行为，并核查依赖分发许可。仓库尚未指定开源许可证。

独立社区项目，与 Google 无隶属关系。
