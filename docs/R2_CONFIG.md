# Cloudflare R2 配置指南

## 概述

文件系统工具支持 Cloudflare R2 作为存储后端。R2 是 S3 兼容的对象存储服务。

## 配置方式

### 方式1: 环境变量（推荐）

```bash
# 设置后端类型为R2
export FILESYSTEM_BACKEND_TYPE=r2

# R2配置
export R2_BUCKET=your-r2-bucket-name
export R2_ACCESS_KEY_ID=your-r2-access-key-id
export R2_SECRET_ACCESS_KEY=your-r2-secret-access-key
export R2_ENDPOINT_URL=https://xxx.r2.cloudflarestorage.com

# 或者使用account_id自动构建endpoint
export R2_ACCOUNT_ID=your-account-id

# 可选配置
export R2_PREFIX=filesystem/  # 对象键前缀
```

### 方式2: .env文件

创建 `.env` 文件：

```bash
FILESYSTEM_BACKEND_TYPE=r2
R2_BUCKET=your-r2-bucket-name
R2_ACCESS_KEY_ID=your-r2-access-key-id
R2_SECRET_ACCESS_KEY=your-r2-secret-access-key
R2_ENDPOINT_URL=https://xxx.r2.cloudflarestorage.com
R2_PREFIX=filesystem/
```

### 方式3: 代码中直接配置

```python
from filesystem_tool import FileSystemTool
from filesystems import S3Backend

# 创建R2后端
r2_backend = S3Backend(
    bucket_name='your-r2-bucket-name',
    aws_access_key_id='your-r2-access-key-id',
    aws_secret_access_key='your-r2-secret-access-key',
    endpoint_url='https://xxx.r2.cloudflarestorage.com',
    region_name='auto',  # R2必须使用'auto'
    prefix='filesystem/'
)

# 创建工具
tool = FileSystemTool(filesystem=r2_backend)

# 使用工具
tool.write_file('/test.txt', 'Hello R2!')
content = tool.read_file('/test.txt')
```

## 环境变量说明

### R2专用环境变量

| 环境变量 | 说明 | 必需 |
|---------|------|------|
| `FILESYSTEM_BACKEND_TYPE` | 设置为 `r2` | 是 |
| `R2_BUCKET` | R2存储桶名称 | 是 |
| `R2_ACCESS_KEY_ID` | R2访问密钥ID | 是 |
| `R2_SECRET_ACCESS_KEY` | R2密钥 | 是 |
| `R2_ENDPOINT_URL` | R2 endpoint URL | 是（或提供R2_ACCOUNT_ID） |
| `R2_ACCOUNT_ID` | Cloudflare账户ID（用于自动构建endpoint） | 否 |
| `R2_PREFIX` | 对象键前缀 | 否 |

### 兼容性环境变量

也支持以下格式（向后兼容）：

- `FILESYSTEM_R2_BUCKET`
- `FILESYSTEM_R2_ACCESS_KEY_ID`
- `FILESYSTEM_R2_SECRET_ACCESS_KEY`
- `FILESYSTEM_R2_ENDPOINT_URL`
- `FILESYSTEM_R2_ACCOUNT_ID`
- `FILESYSTEM_R2_PREFIX`

## 获取R2配置信息

### 1. 获取Account ID

1. 登录 [Cloudflare Dashboard](https://dash.cloudflare.com/)
2. 在右侧边栏找到 **Account ID**

### 2. 创建R2存储桶

1. 进入 **R2** 页面
2. 点击 **Create bucket**
3. 输入存储桶名称

### 3. 创建API Token

1. 在R2页面，点击 **Manage R2 API Tokens**
2. 点击 **Create API Token**
3. 设置权限（至少需要 Object Read & Write）
4. 保存 **Access Key ID** 和 **Secret Access Key**

### 4. 构建Endpoint URL

Endpoint URL格式：`https://<account-id>.r2.cloudflarestorage.com`

或者直接使用 `R2_ACCOUNT_ID` 环境变量，系统会自动构建。

## 使用示例

```python
from filesystem_tool import read_file, write_file, search_files

# 写入文件
write_file("/home/user/test.txt", "Hello from R2!")

# 读取文件
content = read_file("/home/user/test.txt")
print(content)

# 搜索文件
files = search_files("**/*.txt")
print(files)
```

## 与AWS S3的区别

| 配置项 | AWS S3 | Cloudflare R2 |
|--------|--------|---------------|
| backend_type | `s3` | `r2` |
| endpoint_url | 不需要 | 必需 |
| region_name | `us-east-1` 等 | `auto` |
| 凭证来源 | AWS IAM | R2 API Token |
| 环境变量前缀 | `AWS_*` 或 `FILESYSTEM_S3_*` | `R2_*` 或 `FILESYSTEM_R2_*` |

## 故障排除

### 问题：认证失败

- 检查 `R2_ACCESS_KEY_ID` 和 `R2_SECRET_ACCESS_KEY` 是否正确
- 确认API Token有正确的权限
- 验证 `R2_ENDPOINT_URL` 是否正确

### 问题：连接超时

- 检查网络连接
- 确认endpoint URL可访问
- 检查防火墙设置

### 问题：自动回退到database

如果配置不完整，系统会自动回退到database后端，并显示警告信息。检查：
- `FILESYSTEM_BACKEND_TYPE` 是否设置为 `r2`
- 所有必需的R2配置项是否都已设置
