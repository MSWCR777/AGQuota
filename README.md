# AGQuota · Antigravity 额度岛

![AGQuota 额度岛收起与展开效果图](docs/AGQuota-Poster.png)

在屏幕上方查看 Antigravity 各模型组的 **5 小时和 7 天剩余额度**。点击胶囊查看本地重置时间、切换模型组或手动刷新。窗口隐藏时暂停轮询，显示时每 45 秒查询一次。

## 48 秒看懂额度岛

[![点击下载操作视频，查看额度岛在 Windows 桌面上的位置](docs/desktop-preview.jpg)](https://github.com/MSWCR777/AGQuota/releases/download/v1.1.0/AGQuota-Desktop.mp4)

**[下载视频（1080p，中文配音）](https://github.com/MSWCR777/AGQuota/releases/download/v1.1.0/AGQuota-Desktop.mp4)** · [下载中文字幕（SRT）](https://github.com/MSWCR777/AGQuota/releases/download/v1.1.0/AGQuota-Desktop.zh.srt)

点击展开查看恢复倒计时，切换模型组，或把额度岛拖到顺手的位置。最小化 Antigravity 时，额度岛会自动隐藏。恢复窗口后，它会回到原位。

视频在 Windows 云端桌面录制，使用未登录的 Antigravity 客户端和样例额度，录制时关闭了悬浮提示。

| 平台 | 实现 | 当前验证 |
| --- | --- | --- |
| macOS 13+ | SwiftUI / AppKit | 原版源码，本地编译与临时签名校验通过 |
| Windows 10/11 | Python / PySide6 | 云端安装、启动、界面切换与卸载测试通过 |

## [下载安装包](https://github.com/MSWCR777/AGQuota/releases/latest)

- macOS 13+（Intel 和 Apple Silicon）下载 AGQuota.dmg，打开后拖入 Applications。
- Windows x64 下载 AGQuota-Setup-x64.exe，按向导安装，从开始菜单运行。

Mac 版使用临时签名，未经公证。Windows 版未签名。系统可能提示无法验证开发者。请核对下载来源和 SHA256SUMS.txt。以下为使用前准备及可选的源码构建说明。

## macOS 界面预览

![额度岛悬浮在模拟工作区的顶部](docs/workspace.png)

收起时，左侧显示 5 小时剩余额度，右侧显示 7 天剩余额度。点击胶囊可查看恢复时间，切换模型组，或手动刷新。

<p align="center">
  <img src="docs/compact.png" width="310" alt="收起状态，5 小时剩余 78%，7 天剩余 54%"><br>
  <img src="docs/expanded.png" width="406" alt="展开状态，显示模型组、额度进度条和恢复倒计时">
</p>

额度岛由 macOS 原版 SwiftUI 组件渲染，数值为演示数据。首图的工作区背景为模拟场景。Windows 版界面有所不同。

## Windows 实测画面

以下图片来自 [GitHub Actions 的 Windows 测试](https://github.com/MSWCR777/AGQuota/actions/runs/52751597203)。测试安装 EXE 后，以演示模式启动程序，依次点击胶囊和模型标签，直接截取程序窗口。图中使用模拟额度，缩放为 200%。

<p align="center"><img src="docs/windows-compact.png" width="264" alt="Windows 收起状态"></p>

| 展开 · Gemini | 切换至 Claude &amp; GPT |
| --- | --- |
| ![Gemini 额度面板](docs/windows-expanded.png) | ![Claude 和 GPT 额度面板](docs/windows-claude.png) |

在 Windows 上运行 `AGQuota.exe --demo` 可查看同样的示例。正常启动时会读取本机 CLI。字体和窗口阴影随操作系统变化。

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

首次用 `--always` 强制显示。去掉该参数后，仅检测到有标题、未最小化的 Antigravity.exe 窗口时显示，暂未区分虚拟桌面。左键拖动胶囊或展开面板的标题栏移动，松开后记住位置。找不到 CLI 时可在启动前设置 `$env:AGY_PATH` 为可信 agy.exe 的完整路径。退出时正在进行的查询可能需要最多 45 秒结束。

打包命令如下。请保留整个 dist/AGQuota 目录，运行其中的 AGQuota.exe。

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --windowed --onedir --name AGQuota island.py
```

## GitHub 构建

推送后，Actions 的 Package 工作流会执行 ci/mac.sh 和 ci/windows.ps1，分别生成 DMG 和 EXE，并执行启动检查。Windows 任务还会运行解析测试、模拟界面测试和安装卸载检查。构建无需个人登录信息。仓库尚未指定开源许可证。

独立社区项目，与 Google 无隶属关系。
