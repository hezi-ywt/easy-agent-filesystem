# 文件系统Agent架构设计

## 设计概述

本文件系统Agent采用**策略模式（Strategy Pattern）**设计，支持多种存储后端，提供统一的文件操作接口。

## 架构图

```
┌─────────────────────────────────────────────────────────┐
│              FileSystemAgent (统一接口)                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐             │
│  │  read()  │  │ write()  │  │  edit()  │  ...         │
│  └──────────┘  └──────────┘  └──────────┘             │
└─────────────────────────────────────────────────────────┘
                        │
                        │ 委托给
                        ▼
        ┌───────────────────────────────┐
        │   FileSystemBackend (抽象基类) │
        │     定义统一接口规范            │
        └───────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
        ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ Database     │ │ S3Backend    │ │ LocalFile    │
│ Backend      │ │              │ │ SystemBackend │
│              │ │              │ │              │
│ SQLAlchemy   │ │ boto3        │ │ pathlib      │
│ SQLite/      │ │ AWS S3       │ │ os           │
│ PostgreSQL   │ │              │ │              │
└──────────────┘ └──────────────┘ └──────────────┘
```

## 核心组件

### 1. FileSystemBackend (抽象基类)

**位置**: `filesystems/base.py`

**职责**:
- 定义所有后端必须实现的接口
- 提供路径标准化等通用方法

**核心方法**:
- `read()` - 读取文件
- `write()` - 写入文件
- `edit()` - 编辑文件
- `glob()` - 文件搜索
- `grep()` - 内容搜索
- `list_directory()` - 列出目录
- `exists()` - 检查存在
- `is_file()` - 检查是否为文件
- `is_directory()` - 检查是否为目录
- `delete()` - 删除文件/目录

### 2. DatabaseBackend (数据库后端)

**位置**: `filesystems/database.py`

**实现方式**:
- 使用SQLAlchemy ORM
- 数据库表结构：`FileSystemNode`
- 支持SQLite、PostgreSQL等数据库

**特点**:
- ✅ 支持事务
- ✅ 存储元数据（创建时间、修改时间、文件大小）
- ✅ 适合中小规模文件
- ⚠️ 大文件可能影响性能

**数据模型**:
```python
FileSystemNode:
  - id: 主键
  - name: 文件名
  - path: 完整路径（唯一索引）
  - is_directory: 是否为目录
  - content: 文件内容（Text类型）
  - parent_id: 父节点ID
  - size: 文件大小
  - created_at: 创建时间
  - updated_at: 更新时间
```

### 3. S3Backend (S3对象存储后端)

**位置**: `filesystems/s3.py`

**实现方式**:
- 使用boto3库操作AWS S3
- 将文件路径映射为S3对象键
- 支持前缀（prefix）模拟目录结构

**特点**:
- ✅ 可扩展性强
- ✅ 高可用性
- ✅ 适合云环境
- ⚠️ 需要AWS凭证
- ⚠️ 可能有网络延迟

**路径映射**:
```
虚拟路径: /home/user/test.txt
S3键:    filesystem-agent/home/user/test.txt
         (prefix + 路径)
```

### 4. LocalFileSystemBackend (本地文件系统后端)

**位置**: `filesystems/local.py`

**实现方式**:
- 使用pathlib和os模块
- 直接操作本地文件系统
- 路径安全检查防止遍历攻击

**特点**:
- ✅ 性能最好
- ✅ 可以直接访问文件
- ✅ 支持大文件
- ⚠️ 受本地磁盘限制

**路径映射**:
```
虚拟路径: /home/user/test.txt
本地路径: /root_path/home/user/test.txt
```

### 5. FileSystemAgent (统一接口)

**位置**: `filesystem_agent.py`

**职责**:
- 封装后端实例
- 提供统一的API接口
- 支持运行时切换后端

**设计模式**:
- 策略模式：通过切换后端实现不同存储策略
- 委托模式：将操作委托给后端实现

## 设计优势

### 1. 可扩展性
- 新增存储后端只需实现`FileSystemBackend`接口
- 不影响现有代码

### 2. 统一接口
- 所有后端使用相同的API
- 代码可以在不同后端间无缝切换

### 3. 解耦合
- Agent与具体后端实现解耦
- 后端之间相互独立

### 4. 灵活性
- 支持运行时切换后端
- 可以根据场景选择最适合的后端

## 使用场景

### 开发测试
```python
# 使用内存数据库，快速测试
agent = FileSystemAgent(backend_type='database')
```

### 本地开发
```python
# 使用本地文件系统，方便调试
agent = FileSystemAgent(backend_type='local', root_path='./dev_files')
```

### 生产环境
```python
# 使用S3，高可用性
agent = FileSystemAgent(
    backend_type='s3',
    bucket_name='production-bucket',
    ...
)
```

### 混合使用
```python
# 开发时用本地，生产时用S3
if os.getenv('ENV') == 'production':
    agent = FileSystemAgent(backend_type='s3', ...)
else:
    agent = FileSystemAgent(backend_type='local', ...)
```

## 扩展指南

### 添加新的存储后端

1. **创建后端类**:
```python
from filesystems.base import FileSystemBackend

class MyCustomBackend(FileSystemBackend):
    def __init__(self, ...):
        # 初始化代码
        pass
    
    def read(self, file_path: str) -> str:
        # 实现读取逻辑
        pass
    
    # 实现其他必需方法
    ...
```

2. **注册后端**:
```python
# 在 filesystems/__init__.py 中添加
from .my_custom import MyCustomBackend
__all__ = [..., 'MyCustomBackend']
```

3. **在Agent中支持**:
```python
# 在 filesystem_agent.py 的 _create_backend 方法中添加
elif backend_type == 'my_custom':
    return MyCustomBackend(**kwargs)
```

## 性能考虑

### 数据库后端
- **小文件**: 性能优秀
- **大文件**: 可能影响性能，建议文件大小 < 10MB
- **文件数量**: 建议 < 100,000 个文件

### S3后端
- **网络延迟**: 每次操作都有网络开销
- **批量操作**: 考虑使用批量API优化
- **缓存**: 可以考虑添加本地缓存层

### 本地文件系统后端
- **性能**: 最佳
- **限制**: 受本地磁盘空间限制
- **并发**: 需要注意文件锁

## 安全考虑

### 路径安全
- 所有后端都进行路径标准化
- 本地后端防止路径遍历攻击
- S3后端使用前缀隔离

### 权限控制
- 数据库后端：依赖数据库权限
- S3后端：依赖IAM策略
- 本地后端：依赖文件系统权限

## 未来扩展

可能的扩展方向：
1. **缓存层**: 添加Redis缓存提升性能
2. **版本控制**: 支持文件版本管理
3. **权限系统**: 细粒度的访问控制
4. **加密存储**: 支持文件加密
5. **多后端同步**: 支持多个后端数据同步
6. **异步操作**: 支持异步IO提升性能
