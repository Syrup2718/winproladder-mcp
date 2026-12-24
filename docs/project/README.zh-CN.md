<p align="center">
  <img src="../../assets/banner.png" alt="WinProLadder MCP" width="100%">
</p>

<div align="center">
  <h1>WinProLadder MCP</h1>
  <p>让 AI 将控制需求转成 WinProLadder 梯形图与项目文件</p>
  <p>
    <a href="https://github.com/Syrup2718/winproladder-mcp/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/Syrup2718/winproladder-mcp?style=flat&amp;labelColor=555&amp;color=356f9e"></a>
    <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat&amp;labelColor=555&amp;color=526d82&amp;logo=python&amp;logoColor=white"></a>
    <a href="../../LICENSE"><img alt="License" src="https://img.shields.io/github/license/Syrup2718/winproladder-mcp?style=flat&amp;labelColor=555&amp;color=c4a7ff"></a>
    <a href="https://tdqs.dev/reports/qxbass5qty"><img alt="TDQS" src="https://tdqs.dev/reports/qxbass5qty/badge.svg"></a>
    <a href="https://github.com/Syrup2718/winproladder-mcp"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/Syrup2718/winproladder-mcp?style=flat&amp;labelColor=555&amp;color=f2cc60"></a>
  </p>
  <p><a href="../../README.md">繁體中文</a> · <strong>简体中文</strong> · <a href="README.en.md">English</a></p>
</div>

通过 MCP 连接 AI Agent，用自然语言描述需求，即可生成 `.ldr` 梯形图、`.pdw` 项目、`.spf` 监视页或 `.tab` 寄存器表。

> [!IMPORTANT]
> 本项目是非官方的离线工具，不会连接或下载程序到 PLC。

当前源码另含尚未发布的 24MA 模板重编译与有符号混合表支持；
使用流程见 [6NTC 指南](../6ntc.md)，版本状态见 [Unreleased](CHANGELOG.md#unreleased)。

## 演示视频

<p align="center">
  <a href="https://youtu.be/Ca4wp7I-jjk">
    <img src="https://i.ytimg.com/vi/Ca4wp7I-jjk/maxresdefault.jpg" alt="观看 3 分钟演示" width="800">
    <br>
    <strong>▶ 观看 3 分钟演示</strong>
  </a>
</p>

## 功能

- 生成启停、自保持、定时、计数与顺序控制，支持多种原生 FUNC。
- 为已支持的 FBs 机型直接生成 `.pdw`，可内嵌分区、网络与元件注释。
- 读取、分析、比较与修改 `.ldr`；按要求生成元件注释。
- 生成独立 `.spf` 监视页，可设置页名、设备、坐标与显示格式，见 [SPF 范围](../spf-format.md)。
- 生成单／多表 `.tab`，支持动态／固定配置、16／32-bit 数值及中文注释，见 [TAB 文档](../tab-format.md)。
- 写入文件前检查 I/O、工作区策略与输出数据，可附离线验收用例。

支持范围见 [功能总览](FEATURES.md)与 [PDW 说明](../pdw-format.md)。

## 安装

下载源代码，在项目目录执行：

**Windows PowerShell**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

**macOS / Linux**

```sh
sh install.sh
```

安装时从列表选择 Codex、Claude、Cursor、Gemini CLI、VS Code 等客户端，安装器会备份并合并配置，再按提示重新连接。
也可选择只生成配置文件，手动加入其他 MCP 客户端。详细步骤见 [安装指南](../installation.md)。

Git 安装可在停止 MCP server 后，用 `powershell -NoProfile -ExecutionPolicy Bypass -File .\update.ps1`
（macOS／Linux：`sh update.sh`）一行更新并保留配置。旧版首次更新和 ZIP 安装见 [更新说明](../installation.md#更新與移除)。

## 使用

把控制条件与 I/O 告诉 Agent，例如：

> X0 启动、X1=1 停止、Y0 自保持，停止优先。验证后生成 motor.ldr。

需要完整项目时，可指定机型并改为生成 `.pdw`；需要元件注释时一并提出。
需要独立监视页时，可要求「生成 FBs-20MC 的 watch.spf，监视 R300～R308，排成三列」。
需要寄存器表时，可要求「将 R100、R200 的两张表放入同一个 values.tab，包含 32-bit
数值和中文注释」。固定配置请明确指定 word 长度。
输出默认保存于 `artifacts/`，不覆盖同名文件。

生成后仍需在 WinProLadder 核对，再进行实机测试；离线验收不代表设备行为已验证。

## 文档

[快速开始](../quickstart.md) · [FUNC 支持表](../supported-functions.md) ·
[验证范围](../verification.md) · [完整文档](../README.md)

版本变更见 [CHANGELOG](CHANGELOG.md)，参与开发请看 [贡献指南](CONTRIBUTING.md)。
其余中文文档目前以繁体中文提供。

## 许可

原创代码与文档采用 [MIT License](../../LICENSE)，Copyright © 2026 syrup2718。
