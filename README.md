# 🚀 Agent 文件系统抽象层

> 为基于文件系统的 AI Agent 提供**灵活、统一、可扩展**的文件系统抽象层

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-easy--agent--filesystem-blue)](https://github.com/hezi-ywt/easy-agent-filesystem)

## ✨ 为什么选择我们？

**为 AI Agent 量身打造的文件系统解决方案**

- 🎯 **统一接口，多种后端** - 一套 API，支持数据库、本地文件系统、AWS S3、Cloudflare R2
- ⚡ **开箱即用** - 零配置启动，默认使用内存数据库，无需任何设置
- 🔄 **无缝切换** - 只需修改配置，无需改代码，轻松切换存储后端
- 🛡️ **自动回退** - 配置错误时自动回退到安全的后端，确保系统稳定
- 🤖 **Agent 友好** - 提供直接可调用的工具函数，完美适配 Agent 开发
- 📚 **文档完善** - 详细的使用指南、配置文档和故障排除指南

## 🎯 核心价值

为 **基于文件系统的 AI Agent** 提供更灵活的配置和存储选择，让 Agent 能够：

- ✅ 专注于业务逻辑，而非存储细节
- ✅ 在不同环境中使用不同的存储后端
- ✅ 轻松迁移和扩展存储方案
- ✅ 享受统一的文件操作接口

## 🌟 功能特性

### 核心文件操作

| 功能 | 说明 | 示例 |
|------|------|------|
| 📖 **读取** | 读取文件内容 | `read_file('/path/to/file.txt')` |
| ✍️ **写入** | 写入或覆盖文件 | `write_file('/path/to/file.txt', 'content')` |
| ✏️ **编辑** | 字符串替换编辑 | `edit_file('/file.txt', 'old', 'new')` |
| 🔍 **文件搜索** | 通配符搜索（`*`, `?`, `**`） | `search_files('**/*.txt')` |
| 🔎 **内容搜索** | 正则表达式搜索 | `search_content(r'def \w+')` |
| 📁 **目录列表** | 列出目录内容 | `list_directory('/home/user')` |
| ✅ **路径检查** | 检查文件/目录存在性 | `file_exists('/path')` |
| 🗑️ **删除** | 删除文件或目录 | `delete_file('/path', recursive=True)` |

### 存储后端支持

| 后端 | 适用场景 | 特点 |
|------|----------|------|
| 🗄️ **数据库** | 开发测试、小规模文件 | 支持事务、元数据管理 |
| 💾 **本地文件系统** | 本地开发、直接访问 | 高性能、支持大文件 |
| ☁️ **AWS S3** | 生产环境、大规模存储 | 高可用、可扩展 |
| ⚡ **Cloudflare R2** | 全球加速、成本优化 | S3兼容、无出口费用 |

### 核心优势

- 🎯 **统一 API** - 所有后端使用相同的接口，代码无需修改
- ⚙️ **灵活配置** - 环境变量、`.env` 文件、代码配置多种方式
- 🛡️ **自动回退** - 配置错误时自动回退到安全的数据库后端
- 📦 **零依赖冲突** - 最小化依赖，避免版本冲突
- 🚀 **开箱即用** - 默认配置即可使用，无需额外设置

## 🚀 快速开始

### 5 分钟快速上手

```python
from filesystem_tool import read_file, write_file, search_files

# 1. 写入文件（无需任何配置，默认使用内存数据库）
write_file('/home/user/test.txt', 'Hello, World!')

# 2. 读取文件
content = read_file('/home/user/test.txt')
print(content)  # 输出: Hello, World!

# 3. 搜索文件
txt_files = search_files('**/*.txt')
print(txt_files)  # ['/home/user/test.txt']
```

### 切换存储后端（只需修改配置）

```bash
# .env 文件
FILESYSTEM_BACKEND_TYPE=r2
R2_BUCKET=my-bucket
R2_ACCESS_KEY_ID=your-key
R2_SECRET_ACCESS_KEY=your-secret
R2_ENDPOINT_URL=https://xxx.r2.cloudflarestorage.com
```

**代码无需修改！** 同样的 API，自动使用 R2 存储。

## 📦 安装

```bash
# 克隆项目
git clone <repository-url>
cd agent_base

# 安装依赖
pip install -r requirements.txt
```

### 依赖要求

- Python 3.9+
- SQLAlchemy >= 2.0.0
- boto3 >= 1.26.0（仅 S3/R2 后端需要）

## 🎯 使用示例

### 基础操作

```python
from filesystem_tool import (
    read_file, write_file, edit_file,
    search_files, search_content,
    list_directory, file_exists
)

# 写入文件
write_file('/project/readme.md', '# My Project\n\nHello!')

# 读取文件
content = read_file('/project/readme.md')

# 编辑文件
edit_file('/project/readme.md', 'Hello', 'Hello World')

# 搜索所有 .md 文件
md_files = search_files('**/*.md')

# 搜索包含特定内容
results = search_content('Hello', case_sensitive=False)

# 列出目录
items = list_directory('/project')
for item in items:
    print(f"{'📁' if item['is_directory'] else '📄'} {item['name']}")
```

### 不同后端配置

#### 数据库后端（默认）

```bash
# 无需配置，直接使用
# 或设置环境变量
export FILESYSTEM_BACKEND_TYPE=database
export FILESYSTEM_DB_URL=sqlite+pysqlite:///./filesystem.db
```

#### 本地文件系统

```bash
export FILESYSTEM_BACKEND_TYPE=local
export FILESYSTEM_LOCAL_ROOT=./files
```

#### AWS S3

```bash
export FILESYSTEM_BACKEND_TYPE=s3
export FILESYSTEM_S3_BUCKET=my-bucket
export AWS_ACCESS_KEY_ID=your-key
export AWS_SECRET_ACCESS_KEY=your-secret
export AWS_REGION=us-east-1
```

#### Cloudflare R2

```bash
export FILESYSTEM_BACKEND_TYPE=r2
export R2_BUCKET=my-bucket
export R2_ACCESS_KEY_ID=your-key
export R2_SECRET_ACCESS_KEY=your-secret
export R2_ENDPOINT_URL=https://xxx.r2.cloudflarestorage.com
```

## 🏗️ 架构设计

```
FileSystemTool (统一接口)
    ├── DatabaseBackend (数据库存储)
    ├── S3Backend (AWS S3对象存储)
    ├── S3Backend (Cloudflare R2对象存储，使用endpoint_url)
    └── LocalFileSystemBackend (本地文件系统)
```

**设计模式**：策略模式（Strategy Pattern）

- 统一的抽象接口 `FileSystemBackend`
- 多种具体实现，可无缝切换
- 配置驱动的后端选择

## 📚 文档

完整的文档位于 `docs/` 目录：

| 文档 | 说明 |
|------|------|
| [📖 文档索引](docs/README.md) | 所有文档的索引和快速导航 |
| [🚀 使用指南](docs/USAGE.md) | 文件系统工具的详细使用方法 |
| [⚙️ 环境变量配置](docs/ENV_CONFIG.md) | 完整的环境变量配置说明 |
| [☁️ R2配置指南](docs/R2_CONFIG.md) | Cloudflare R2 详细配置 |
| [🏗️ 架构设计](docs/ARCHITECTURE.md) | 系统架构和设计说明 |
| [🔧 故障排除](docs/TROUBLESHOOTING.md) | 常见问题和解决方案 |

## 📊 项目信息

- **项目进度**：查看 [PROJECT.md](PROJECT.md) 了解详细进度和规划
- **更新日志**：查看 [CHANGELOG.md](CHANGELOG.md) 了解版本更新
- **支持的后端**：4 种（数据库、本地、S3、R2）
- **文件操作**：9 种核心操作
- **配置选项**：20+ 个环境变量
- **代码行数**：1700+ 行

## 🎯 适用场景

### 对于 AI Agent 开发者

- ✅ 快速为 Agent 添加文件系统能力
- ✅ 在不同环境使用不同的存储方案
- ✅ 轻松迁移和扩展存储后端
- ✅ 统一的文件操作接口

### 典型使用场景

1. **开发阶段**：使用数据库后端，快速迭代
2. **测试阶段**：使用本地文件系统，便于调试
3. **生产环境**：使用 S3/R2，享受云存储的优势

## ⚠️ 注意事项

1. **路径格式**：统一使用正斜杠 `/`，会自动处理反斜杠
2. **路径标准化**：所有路径都会标准化，确保以 `/` 开头
3. **自动创建目录**：写入文件时会自动创建不存在的父目录
4. **删除目录**：删除非空目录需要设置 `recursive=True`
5. **S3/R2 配置**：需要安装 `boto3` 并配置相应的凭证
6. **安全**：本地文件系统后端会进行路径安全检查，防止路径遍历攻击

## 📈 项目状态

- ✅ **核心功能**：已完成
- ✅ **多后端支持**：已完成
- ✅ **文档**：已完成
- 🔄 **性能优化**：进行中
- 📋 **测试覆盖**：计划中

详细进度请查看 [PROJECT.md](PROJECT.md)

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

---

**为 AI Agent 提供灵活的文件系统抽象层** 🚀
