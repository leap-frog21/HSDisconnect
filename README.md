# 炉石拔线助手套件 (HSDisconnect)

macOS（Apple Silicon `arm64`）炉石传说手动拔线按钮与重连兼容版 HSTracker 套件：在酒馆战棋对局中通过悬浮按钮或快捷键 `Control + Option + D` 手动重置当前对局 TCP 连接，并在同局多次重连后由补丁版 HSTracker（基于 HearthSim/HSTracker 3.7.0）继续保留阵容与胜率预测。

## 核心特性

- **精确目标匹配，保护战网连接**：每次手动拔线时实时读取当前对局日志中的游戏服 IP 与端口，仅关闭唯一匹配的炉石 TCP 连接；离开对局后清除旧目标，匹配不唯一时自动取消，保留战网登录连接。
- **双通道拔线后端**：
  - **Clash Verge TUN 模式**：启用 TUN 且 Clash 可唯一匹配对局连接时自动走 Clash API 断开；
  - **macOS 原生本机拔线（无需 Clash TUN）**：支持一次性授权轻量辅助程序，在系统代理或无代理环境下直接重置精确匹配的炉石 IPv4 TCP 连接，日常点击无需输密码。
- **随炉石自动启停**：通过用户级 `LaunchAgent` 在炉石启动时自动打开拔线悬浮按钮与 HSTracker，退出炉石时同步关闭。

## 下载与安装

前往本仓库的 [Releases](https://github.com/leap-frog21/HSDisconnect/releases) 页面下载最新版 `Hearthstone-Disconnect-Suite-*-arm64.zip`（需 macOS 14+、Apple Silicon 及 Python 3.10+）：

1. 正常退出炉石传说，解压整个 ZIP 压缩包。
2. 由于未购买 Apple 付费公证，先在终端对解压目录执行一次放行命令，再运行安装脚本：

```zsh
xattr -cr /你的/解压目录
bash /你的/解压目录/安装3.0.command
```

> 安装脚本会自动探测本机 Python 3.10+（也可通过 `HS_SUITE_PYTHON=/path/to/python3` 手动指定），校验包内 `package-manifest.json`，将 `HSDisconnect.app` 与重连兼容版 `HSTracker.app` 安装到 `/Applications/` 并配置自动启停。

3. **（可选）启用无需 Clash TUN 的 macOS 原生拔线**：在解压目录执行一次以下命令，并在系统弹窗完成管理员授权（仅授权该固定路径辅助程序，日常拔线免输密码）：

```zsh
/usr/bin/python3 /你的/解压目录/install_native_reset.py
```

4. 启动炉石后，悬浮按钮与 HSTracker 会自动出现；点击按钮或按 `Control + Option + D` 手动触发拔线（按钮内置约 5 秒冷却，不会自动触发）。

> 详细安装、排障与停用/卸载说明见 [suite/INSTALL-README.md](suite/INSTALL-README.md)；源码与重新打包方法见 [suite/README.md](suite/README.md)。

## 源码、许可与免责说明

- `suite/` 包含拔线悬浮按钮（Swift）、双通道 Python 后端、自启管理程序、安装器、打包脚本与离线单元测试。
- HSTracker 上游基线固定为 `8d5ff46962ad485136cbc863ab62752004bdbe49`，全部改动位于根目录 `reconnect.patch`。
- 上游版权声明与 MIT 许可证完整保留。本项目不是暴雪（Blizzard）或 HearthSim 官方发行版；手动断线重连属于客户端网络操作，请自行评估使用风险。
