# 故障排除指南

## 快速修复

### S3/R2认证错误

如果遇到 `InvalidAccessKeyId` 或 `SignatureDoesNotMatch` 错误，说明系统尝试使用S3/R2但凭证无效。

#### 快速修复方法

**方法1: 设置环境变量（推荐）**

```bash
export FILESYSTEM_BACKEND_TYPE=database
```

然后在Python中：

```python
from filesystem_tool import get_filesystem_tool
tool = get_filesystem_tool()  # 现在会使用数据库后端
```

**方法2: 创建.env文件**

在项目根目录创建 `.env` 文件：

```bash
FILESYSTEM_BACKEND_TYPE=database
FILESYSTEM_DB_URL=sqlite+pysqlite:///:memory:
```

**方法3: 在代码中强制指定**

```python
from filesystem_tool import FileSystemTool
from filesystems import DatabaseBackend

# 直接使用数据库后端
backend = DatabaseBackend(db_url='sqlite+pysqlite:///:memory:')
tool = FileSystemTool(filesystem=backend)

# 使用工具
tool.write_file('/test.txt', 'Hello')
```

## 详细故障排除

### S3认证错误

#### 错误信息
```
ValueError: S3认证失败 (InvalidAccessKeyId): The AWS Access Key Id you provided does not exist in our records.
```

#### 解决方案

**方案1: 切换到数据库后端（推荐用于开发测试）**

```bash
export FILESYSTEM_BACKEND_TYPE=database
export FILESYSTEM_DB_URL=sqlite+pysqlite:///:memory:
```

**方案2: 切换到本地文件系统**

```bash
export FILESYSTEM_BACKEND_TYPE=local
export FILESYSTEM_LOCAL_ROOT=./files
```

**方案3: 配置正确的AWS凭证**

```bash
export FILESYSTEM_BACKEND_TYPE=s3
export FILESYSTEM_S3_BUCKET=your-bucket-name
export AWS_ACCESS_KEY_ID=your-valid-access-key
export AWS_SECRET_ACCESS_KEY=your-valid-secret-key
export AWS_REGION=us-east-1
```

#### 检查当前配置

```python
from config import config
fs_config = config.get_filesystem_config()
print(f"后端类型: {fs_config['backend_type']}")
print(f"S3配置: {fs_config['s3']}")
print(f"R2配置: {fs_config['r2']}")
```

## 常见问题

### 1. 如何查看当前使用的后端类型？

```python
from config import config
print(config.get('FILESYSTEM_BACKEND_TYPE', 'database'))
```

### 2. 如何临时切换后端？

```python
from filesystem_tool import FileSystemTool
from filesystems import DatabaseBackend

# 创建自定义后端
backend = DatabaseBackend(db_url='sqlite+pysqlite:///:memory:')
tool = FileSystemTool(filesystem=backend)

# 使用工具
tool.write_file('/test.txt', 'Hello')
```

### 3. 环境变量没有生效？

- 确保 `.env` 文件在项目根目录
- 检查环境变量是否正确设置：`echo $FILESYSTEM_BACKEND_TYPE`
- 重启Python进程以重新加载环境变量

### 4. 如何清除环境变量？

```bash
unset FILESYSTEM_BACKEND_TYPE
unset FILESYSTEM_S3_BUCKET
unset AWS_ACCESS_KEY_ID
unset AWS_SECRET_ACCESS_KEY
unset R2_BUCKET
unset R2_ACCESS_KEY_ID
unset R2_SECRET_ACCESS_KEY
```

### 5. R2配置错误？

如果R2配置不完整，系统会自动回退到database后端。检查：
- `R2_BUCKET` 是否设置
- `R2_ACCESS_KEY_ID` 和 `R2_SECRET_ACCESS_KEY` 是否正确
- `R2_ENDPOINT_URL` 或 `R2_ACCOUNT_ID` 是否提供

详细配置请参考 [R2配置指南](R2_CONFIG.md)。
