# 环境变量配置指南

## 概述

文件系统工具支持通过环境变量或 `.env` 文件进行配置。

## 配置方式

### 方式1: 环境变量

```bash
export FILESYSTEM_BACKEND_TYPE=database
export FILESYSTEM_DB_URL=sqlite+pysqlite:///:memory:
```

### 方式2: .env文件（推荐）

在项目根目录创建 `.env` 文件（参考 `.env.example`）：

```bash
cp .env.example .env
# 然后编辑 .env 文件
```

## 配置项说明

### 后端类型

| 环境变量 | 说明 | 可选值 | 默认值 |
|---------|------|--------|--------|
| `FILESYSTEM_BACKEND_TYPE` | 后端类型 | `database`, `local`, `s3`, `r2` | `database` |

### 数据库配置

| 环境变量 | 说明 | 默认值 |
|---------|------|--------|
| `FILESYSTEM_DB_URL` | 数据库连接URL | `sqlite+pysqlite:///:memory:` |
| `FILESYSTEM_DB_ECHO` | 是否打印SQL | `false` |

**数据库URL示例：**
- SQLite内存: `sqlite+pysqlite:///:memory:`
- SQLite文件: `sqlite+pysqlite:///./filesystem.db`
- PostgreSQL: `postgresql://user:pass@localhost/dbname`
- MySQL: `mysql+pymysql://user:pass@localhost/dbname`

### AWS S3配置

| 环境变量 | 说明 | 必需 |
|---------|------|------|
| `FILESYSTEM_S3_BUCKET` | S3存储桶名称 | 是 |
| `AWS_ACCESS_KEY_ID` | AWS访问密钥ID | 是 |
| `AWS_SECRET_ACCESS_KEY` | AWS密钥 | 是 |
| `AWS_REGION` | AWS区域 | 是 |
| `FILESYSTEM_S3_PREFIX` | 对象键前缀 | 否 |

### Cloudflare R2配置

| 环境变量 | 说明 | 必需 |
|---------|------|------|
| `R2_BUCKET` | R2存储桶名称 | 是 |
| `R2_ACCESS_KEY_ID` | R2访问密钥ID | 是 |
| `R2_SECRET_ACCESS_KEY` | R2密钥 | 是 |
| `R2_ENDPOINT_URL` | R2 endpoint URL | 是（或提供R2_ACCOUNT_ID） |
| `R2_ACCOUNT_ID` | Cloudflare账户ID | 否（用于自动构建endpoint） |
| `R2_PREFIX` | 对象键前缀 | 否 |

**兼容格式（也支持）：**
- `FILESYSTEM_R2_BUCKET`
- `FILESYSTEM_R2_ACCESS_KEY_ID`
- `FILESYSTEM_R2_SECRET_ACCESS_KEY`
- `FILESYSTEM_R2_ENDPOINT_URL`
- `FILESYSTEM_R2_ACCOUNT_ID`
- `FILESYSTEM_R2_PREFIX`

### 本地文件系统配置

| 环境变量 | 说明 | 默认值 |
|---------|------|--------|
| `FILESYSTEM_LOCAL_ROOT` | 本地文件系统根目录 | `./` |

## 配置示例

### 示例1: 数据库后端（默认）

```bash
# .env 文件
FILESYSTEM_BACKEND_TYPE=database
FILESYSTEM_DB_URL=sqlite+pysqlite:///:memory:
```

### 示例2: 本地文件系统

```bash
# .env 文件
FILESYSTEM_BACKEND_TYPE=local
FILESYSTEM_LOCAL_ROOT=./my_files
```

### 示例3: AWS S3

```bash
# .env 文件
FILESYSTEM_BACKEND_TYPE=s3
FILESYSTEM_S3_BUCKET=my-s3-bucket
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
AWS_REGION=us-east-1
FILESYSTEM_S3_PREFIX=filesystem/
```

### 示例4: Cloudflare R2

```bash
# .env 文件
FILESYSTEM_BACKEND_TYPE=r2
R2_BUCKET=my-r2-bucket
R2_ACCESS_KEY_ID=your-r2-access-key-id
R2_SECRET_ACCESS_KEY=your-r2-secret-access-key
R2_ENDPOINT_URL=https://xxx.r2.cloudflarestorage.com
R2_PREFIX=filesystem/
```

或使用account_id：

```bash
# .env 文件
FILESYSTEM_BACKEND_TYPE=r2
R2_BUCKET=my-r2-bucket
R2_ACCESS_KEY_ID=your-r2-access-key-id
R2_SECRET_ACCESS_KEY=your-r2-secret-access-key
R2_ACCOUNT_ID=your-cloudflare-account-id
R2_PREFIX=filesystem/
```

## 配置优先级

1. **环境变量**（最高优先级）
2. **.env文件**（如果环境变量未设置）
3. **默认值**（如果都未设置）

## 注意事项

1. `.env` 文件不应提交到版本控制（已在 `.gitignore` 中）
2. 使用 `.env.example` 作为配置模板
3. 环境变量中的值会覆盖 `.env` 文件中的值
4. 如果S3/R2配置不完整，系统会自动回退到database后端

## 验证配置

```python
from config import config

# 查看当前配置
fs_config = config.get_filesystem_config()
print(f"后端类型: {fs_config['backend_type']}")
print(f"S3配置: {fs_config['s3']}")
print(f"R2配置: {fs_config['r2']}")
```
