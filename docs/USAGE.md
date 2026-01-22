# 文件系统工具使用指南

## 概述

`filesystem_tool.py` 提供了直接给Agent使用的工具函数，无需通过Agent包装类。

## 快速开始

### 1. 配置环境变量

创建 `.env` 文件（参考项目根目录的 `env.example`，如果存在）：

```bash
# 文件系统后端类型
FILESYSTEM_BACKEND_TYPE=database

# 数据库配置
FILESYSTEM_DB_URL=sqlite+pysqlite:///:memory:
FILESYSTEM_DB_ECHO=false

# 或使用本地文件系统
# FILESYSTEM_BACKEND_TYPE=local
# FILESYSTEM_LOCAL_ROOT=./files

# 或使用S3
# FILESYSTEM_BACKEND_TYPE=s3
# FILESYSTEM_S3_BUCKET=your-bucket-name
# AWS_ACCESS_KEY_ID=your-key
# AWS_SECRET_ACCESS_KEY=your-secret
```

### 2. 直接使用工具函数

```python
from filesystem_tool import (
    read_file, write_file, edit_file,
    search_files, search_content,
    list_directory, file_exists,
    is_file, is_directory, delete_file
)

# 写入文件
write_file("/path/to/file.txt", "Hello, World!")

# 读取文件
content = read_file("/path/to/file.txt")

# 编辑文件
edit_file("/path/to/file.txt", "Hello", "Hi")

# 搜索文件
files = search_files("**/*.txt")

# 搜索内容
results = search_content("pattern", file_path="/path/to/file.txt")

# 列出目录
items = list_directory("/path/to/dir")

# 检查路径
if file_exists("/path/to/file.txt"):
    if is_file("/path/to/file.txt"):
        print("这是一个文件")
    elif is_directory("/path/to/dir"):
        print("这是一个目录")

# 删除文件
delete_file("/path/to/file.txt")
```

## API参考

### 文件操作

#### `read_file(file_path: str) -> str`
读取文件内容

#### `write_file(file_path: str, content: str, create_dirs: bool = True) -> bool`
写入文件内容（覆盖模式）

#### `edit_file(file_path: str, old_string: str, new_string: str, count: int = 0) -> bool`
编辑文件内容（字符串替换）

#### `delete_file(path: str, recursive: bool = False) -> bool`
删除文件或目录

### 搜索操作

#### `search_files(pattern: str) -> List[str]`
搜索文件（支持通配符：`*`, `?`, `**`）

#### `search_content(pattern: str, file_path: Optional[str] = None, case_sensitive: bool = True) -> List[Dict]`
搜索文件内容（支持正则表达式）

### 目录操作

#### `list_directory(dir_path: str = '/') -> List[Dict]`
列出目录内容

### 路径检查

#### `file_exists(path: str) -> bool`
检查路径是否存在

#### `is_file(path: str) -> bool`
检查路径是否为文件

#### `is_directory(path: str) -> bool`
检查路径是否为目录

## 高级用法

### 使用自定义文件系统后端

```python
from filesystem_tool import FileSystemTool
from filesystems import DatabaseBackend

# 创建自定义后端
custom_backend = DatabaseBackend(db_url='sqlite+pysqlite:///custom.db')

# 创建工具实例
tool = FileSystemTool(filesystem=custom_backend)

# 使用工具
tool.write_file("/test.txt", "Hello")
content = tool.read_file("/test.txt")
```

### 获取全局工具实例

```python
from filesystem_tool import get_filesystem_tool

tool = get_filesystem_tool()
# 使用工具...
```

## 配置说明

所有配置通过环境变量或 `.env` 文件管理：

| 环境变量 | 说明 | 默认值 |
|---------|------|--------|
| `FILESYSTEM_BACKEND_TYPE` | 后端类型：database/s3/r2/local | database |
| `FILESYSTEM_DB_URL` | 数据库连接URL | sqlite+pysqlite:///:memory: |
| `FILESYSTEM_DB_ECHO` | 是否打印SQL | false |
| **AWS S3配置** | | |
| `FILESYSTEM_S3_BUCKET` | S3存储桶名称 | - |
| `AWS_ACCESS_KEY_ID` | AWS访问密钥 | - |
| `AWS_SECRET_ACCESS_KEY` | AWS密钥 | - |
| `AWS_REGION` | AWS区域 | - |
| `FILESYSTEM_S3_PREFIX` | S3对象键前缀 | '' |
| **Cloudflare R2配置** | | |
| `R2_BUCKET` | R2存储桶名称 | - |
| `R2_ACCESS_KEY_ID` | R2访问密钥ID | - |
| `R2_SECRET_ACCESS_KEY` | R2密钥 | - |
| `R2_ENDPOINT_URL` | R2 endpoint URL | - |
| `R2_ACCOUNT_ID` | Cloudflare账户ID（可选，用于自动构建endpoint） | - |
| `R2_PREFIX` | R2对象键前缀 | '' |
| **本地文件系统配置** | | |
| `FILESYSTEM_LOCAL_ROOT` | 本地文件系统根目录 | ./ |

## 示例

运行示例代码：

```bash
python3 example_tool.py
```

## 与Agent集成

这些工具函数可以直接被Agent框架调用：

```python
# 在Agent工具注册中
tools = [
    {
        'name': 'read_file',
        'function': read_file,
        'description': '读取文件内容'
    },
    {
        'name': 'write_file',
        'function': write_file,
        'description': '写入文件内容'
    },
    # ... 其他工具
]
```
