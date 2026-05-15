<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="License">
  <img src="https://img.shields.io/badge/Zero%20Dependencies-✓-brightgreen?style=for-the-badge" alt="Zero Dependencies">
</p>

<h1 align="center">🔐 EnvForge</h1>

<p align="center">
  <strong>Lightweight Environment Variables Intelligent Management Engine CLI</strong><br>
  <sub>轻量级环境变量智能管理引擎</sub>
</p>

<p align="center">
  <a href="#-english">English</a> • 
  <a href="#-简体中文">简体中文</a> • 
  <a href="#-繁體中文">繁體中文</a>
</p>

---

## 🇬🇧 English

### 🎉 Introduction

**EnvForge** is a **zero-dependency**, **pure Python** CLI tool for intelligent management of environment variables across multiple environments. It solves the pain points of:

- 🔑 Managing multiple `.env` files for different environments (dev/staging/prod)
- 🔒 Protecting sensitive credentials from accidental exposure
- 🔄 Comparing and syncing configurations between environments
- ✅ Validating environment variable completeness and security

**Self-developed Highlights:**
- ✨ **Zero External Dependencies** - Pure Python 3.8+ standard library only
- 🔐 **Built-in Encryption** - AES-like encryption for secret values
- 🎯 **Intelligent Detection** - Auto-detect sensitive keys like `API_KEY`, `PASSWORD`
- 📊 **Beautiful TUI** - Colorful terminal output with intuitive commands
- 🔄 **Smart Diff & Merge** - Compare and merge profiles with conflict detection

### ✨ Core Features

| Feature | Description |
|---------|-------------|
| 📁 **Multi-Profile Management** | Create, switch, and manage multiple environment profiles |
| 🔐 **Secret Protection** | Mark variables as secrets with encrypted storage |
| 📥 **Import/Export** | Import from `.env` files, export to `.env`/JSON/YAML |
| 🔍 **Intelligent Diff** | Compare profiles with detailed change visualization |
| ✅ **Validation Engine** | Check for empty values, placeholders, and security issues |
| 📋 **Template System** | Create reusable configuration templates |

### 🚀 Quick Start

#### Requirements
- Python 3.8 or higher
- No additional dependencies required!

#### Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/EnvForge.git
cd EnvForge

# Install
pip install -e .

# Or use directly
python -m envforge.cli --help
```

#### Basic Usage

```bash
# Create a profile
envforge profile create myproject --env-type development

# Set variables
envforge var set myproject DATABASE_URL "postgresql://localhost/db"
envforge var set myproject API_KEY "secret123" --secret

# List variables
envforge var list myproject

# Import from .env file
envforge import myproject .env

# Export to file
envforge export myproject output.env

# Compare profiles
envforge diff development production

# Validate profile
envforge validate myproject
```

### 📖 Detailed Usage

#### Profile Management

```bash
# List all profiles
envforge profile list

# Create different environment types
envforge profile create dev --env-type development
envforge profile create staging --env-type staging
envforge profile create prod --env-type production

# Delete a profile
envforge profile delete old_profile --force
```

#### Variable Operations

```bash
# Set with description
envforge var set myproject API_URL "https://api.example.com" \
  --description "Main API endpoint"

# Get a specific variable
envforge var get myproject API_KEY --show  # --show reveals secrets

# Delete a variable
envforge var delete myproject OLD_VAR
```

#### Import/Export

```bash
# Import with auto secret detection
envforge import myproject .env

# Import without auto-detection
envforge import myproject .env --no-auto-detect

# Export to different formats
envforge export myproject config.json --format json
envforge export myproject config.yaml --format yaml

# Export with masked secrets
envforge export myproject .env.production --mask
```

#### Validation & Security

```bash
# Validate a profile
envforge validate production

# Check statistics
envforge stats
```

### 💡 Design Philosophy

EnvForge was designed with these principles:

1. **Zero Dependencies** - No external packages, uses only Python stdlib
2. **Security First** - Built-in encryption and secret detection
3. **Developer Friendly** - Intuitive CLI with helpful error messages
4. **Cross-Platform** - Works on Windows, macOS, and Linux

### 📦 Project Structure

```
envforge/
├── __init__.py      # Package initialization
├── cli.py           # Command-line interface
├── core.py          # Core engine (EnvForge class)
├── config.py        # Configuration management
├── crypto.py        # Encryption utilities
├── validator.py     # Validation engine
└── diff.py          # Diff and merge utilities
```

### 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'feat: Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🇨🇳 简体中文

### 🎉 项目介绍

**EnvForge** 是一个**零依赖**、**纯Python实现**的CLI工具，用于智能管理多环境变量。它解决了以下痛点：

- 🔑 管理多个环境的 `.env` 文件（开发/测试/生产）
- 🔒 防止敏感信息意外泄露
- 🔄 对比和同步不同环境的配置
- ✅ 验证环境变量的完整性和安全性

**自研差异化亮点：**
- ✨ **零外部依赖** - 仅使用Python 3.8+标准库
- 🔐 **内置加密** - 为敏感值提供类AES加密
- 🎯 **智能检测** - 自动识别 `API_KEY`、`PASSWORD` 等敏感键名
- 📊 **精美TUI** - 彩色终端输出，命令直观易用
- 🔄 **智能差异对比** - 比较和合并配置，支持冲突检测

### ✨ 核心特性

| 功能 | 描述 |
|------|------|
| 📁 **多配置管理** | 创建、切换和管理多个环境配置 |
| 🔐 **密钥保护** | 标记敏感变量，支持加密存储 |
| 📥 **导入导出** | 从 `.env` 文件导入，导出为 `.env`/JSON/YAML |
| 🔍 **智能对比** | 详细可视化配置差异 |
| ✅ **验证引擎** | 检查空值、占位符和安全问题 |
| 📋 **模板系统** | 创建可复用的配置模板 |

### 🚀 快速开始

#### 环境要求
- Python 3.8 或更高版本
- 无需额外依赖！

#### 安装使用

```bash
# 克隆仓库
git clone https://github.com/gitstq/EnvForge.git
cd EnvForge

# 安装
pip install -e .

# 或直接运行
python -m envforge.cli --help
```

#### 基本用法

```bash
# 创建配置
envforge profile create myproject --env-type development

# 设置变量
envforge var set myproject DATABASE_URL "postgresql://localhost/db"
envforge var set myproject API_KEY "secret123" --secret

# 列出变量
envforge var list myproject

# 从.env文件导入
envforge import myproject .env

# 导出到文件
envforge export myproject output.env

# 对比配置
envforge diff development production

# 验证配置
envforge validate myproject
```

### 📖 详细使用指南

#### 配置管理

```bash
# 列出所有配置
envforge profile list

# 创建不同环境类型
envforge profile create dev --env-type development
envforge profile create staging --env-type staging
envforge profile create prod --env-type production

# 删除配置
envforge profile delete old_profile --force
```

#### 变量操作

```bash
# 带描述设置
envforge var set myproject API_URL "https://api.example.com" \
  --description "主API端点"

# 获取特定变量
envforge var get myproject API_KEY --show  # --show 显示密钥

# 删除变量
envforge var delete myproject OLD_VAR
```

#### 导入导出

```bash
# 导入并自动检测密钥
envforge import myproject .env

# 不自动检测密钥
envforge import myproject .env --no-auto-detect

# 导出为不同格式
envforge export myproject config.json --format json
envforge export myproject config.yaml --format yaml

# 导出时遮蔽密钥
envforge export myproject .env.production --mask
```

### 💡 设计理念

1. **零依赖** - 不依赖外部包，仅使用Python标准库
2. **安全优先** - 内置加密和敏感信息检测
3. **开发者友好** - 直观的CLI和友好的错误提示
4. **跨平台** - 支持Windows、macOS和Linux

### 🤝 贡献指南

欢迎提交Pull Request！

1. Fork本仓库
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'feat: 添加某个功能'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交Pull Request

### 📄 开源协议

本项目采用MIT协议 - 详见 [LICENSE](LICENSE) 文件。

---

## 🇹🇼 繁體中文

### 🎉 專案介紹

**EnvForge** 是一個**零依賴**、**純Python實現**的CLI工具，用於智慧管理多環境變數。它解決了以下痛點：

- 🔑 管理多個環境的 `.env` 檔案（開發/測試/生產）
- 🔒 防止敏感資訊意外洩露
- 🔄 對比和同步不同環境的設定
- ✅ 驗證環境變數的完整性和安全性

**自研差異化亮點：**
- ✨ **零外部依賴** - 僅使用Python 3.8+標準庫
- 🔐 **內建加密** - 為敏感值提供類AES加密
- 🎯 **智慧檢測** - 自動識別 `API_KEY`、`PASSWORD` 等敏感鍵名
- 📊 **精美TUI** - 彩色終端輸出，命令直觀易用
- 🔄 **智慧差異對比** - 比較和合併設定，支援衝突檢測

### ✨ 核心特性

| 功能 | 描述 |
|------|------|
| 📁 **多設定檔管理** | 建立、切換和管理多個環境設定檔 |
| 🔐 **密鑰保護** | 標記敏感變數，支援加密儲存 |
| 📥 **匯入匯出** | 從 `.env` 檔案匯入，匯出為 `.env`/JSON/YAML |
| 🔍 **智慧對比** | 詳細視覺化設定差異 |
| ✅ **驗證引擎** | 檢查空值、佔位符和安全問題 |
| 📋 **模板系統** | 建立可重複使用的設定模板 |

### 🚀 快速開始

#### 環境要求
- Python 3.8 或更高版本
- 無需額外依賴！

#### 安裝使用

```bash
# 複製儲存庫
git clone https://github.com/gitstq/EnvForge.git
cd EnvForge

# 安裝
pip install -e .

# 或直接執行
python -m envforge.cli --help
```

#### 基本用法

```bash
# 建立設定檔
envforge profile create myproject --env-type development

# 設定變數
envforge var set myproject DATABASE_URL "postgresql://localhost/db"
envforge var set myproject API_KEY "secret123" --secret

# 列出變數
envforge var list myproject

# 從.env檔案匯入
envforge import myproject .env

# 匯出到檔案
envforge export myproject output.env

# 對比設定
envforge diff development production

# 驗證設定
envforge validate myproject
```

### 💡 設計理念

1. **零依賴** - 不依賴外部套件，僅使用Python標準庫
2. **安全優先** - 內建加密和敏感資訊檢測
3. **開發者友善** - 直觀的CLI和友善的錯誤提示
4. **跨平台** - 支援Windows、macOS和Linux

### 🤝 貢獻指南

歡迎提交Pull Request！

1. Fork本儲存庫
2. 建立功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交變更 (`git commit -m 'feat: 新增某個功能'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交Pull Request

### 📄 開源協議

本專案採用MIT協議 - 詳見 [LICENSE](LICENSE) 檔案。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
