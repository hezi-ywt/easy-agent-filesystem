"""
文件系统工具
提供给Agent使用的文件系统操作工具
"""
from typing import List, Dict, Any, Optional
from filesystems.base import FileSystemBackend
from filesystems import DatabaseBackend, S3Backend, LocalFileSystemBackend
from config import config


class FileSystemTool:
    """
    文件系统工具类
    提供给Agent使用的统一接口
    """
    
    def __init__(self, filesystem: Optional[FileSystemBackend] = None):
        """
        初始化文件系统工具
        
        Args:
            filesystem: 文件系统后端实例，如果为None则从配置创建
        """
        if filesystem:
            self.filesystem = filesystem
        else:
            self.filesystem = self._create_filesystem_from_config()
    
    def _create_filesystem_from_config(self) -> FileSystemBackend:
        """从配置创建文件系统后端"""
        fs_config = config.get_filesystem_config()
        backend_type = fs_config['backend_type']
        
        if backend_type == 'database':
            db_config = fs_config['database']
            return DatabaseBackend(
                db_url=db_config['db_url'],
                echo=db_config['echo']
            )
        
        elif backend_type == 's3':
            s3_config = fs_config['s3']
            # 检查S3配置是否完整
            if not s3_config['bucket_name']:
                print("⚠️  S3配置缺少bucket_name，自动回退到database后端")
                db_config = fs_config['database']
                return DatabaseBackend(
                    db_url=db_config['db_url'],
                    echo=db_config['echo']
                )
            if not s3_config['aws_access_key_id'] or not s3_config['aws_secret_access_key']:
                print("⚠️  S3配置缺少AWS凭证，自动回退到database后端")
                db_config = fs_config['database']
                return DatabaseBackend(
                    db_url=db_config['db_url'],
                    echo=db_config['echo']
                )
            try:
                return S3Backend(
                    bucket_name=s3_config['bucket_name'],
                    aws_access_key_id=s3_config['aws_access_key_id'],
                    aws_secret_access_key=s3_config['aws_secret_access_key'],
                    region_name=s3_config['region_name'],
                    endpoint_url=None,  # AWS S3不需要endpoint_url
                    prefix=s3_config['prefix']
                )
            except Exception as e:
                # S3创建失败时自动回退到database
                print(f"⚠️  S3后端创建失败: {str(e)}")
                print("   自动回退到database后端")
                db_config = fs_config['database']
                return DatabaseBackend(
                    db_url=db_config['db_url'],
                    echo=db_config['echo']
                )
        
        elif backend_type == 'r2':
            r2_config = fs_config['r2']
            
            # 检查R2配置是否完整
            missing_configs = []
            if not r2_config['bucket_name']:
                missing_configs.append('R2_BUCKET')
            if not r2_config['access_key_id']:
                missing_configs.append('R2_ACCESS_KEY_ID')
            if not r2_config['secret_access_key']:
                missing_configs.append('R2_SECRET_ACCESS_KEY')
            
            # 如果没有提供endpoint_url，尝试从account_id构建
            endpoint_url = r2_config['endpoint_url']
            if not endpoint_url:
                if r2_config['account_id']:
                    endpoint_url = f"https://{r2_config['account_id']}.r2.cloudflarestorage.com"
                else:
                    missing_configs.append('R2_ENDPOINT_URL 或 R2_ACCOUNT_ID')
            
            if missing_configs:
                print(f"⚠️  R2配置不完整，缺少: {', '.join(missing_configs)}")
                print("   自动回退到database后端")
                db_config = fs_config['database']
                return DatabaseBackend(
                    db_url=db_config['db_url'],
                    echo=db_config['echo']
                )
            
            # 验证和清理endpoint_url格式
            if endpoint_url:
                # 清理endpoint_url（移除可能的bucket名称等路径部分）
                # endpoint_url应该是 https://xxx.r2.cloudflarestorage.com，不应该包含路径
                from urllib.parse import urlparse
                parsed = urlparse(endpoint_url)
                if parsed.path and parsed.path != '/':
                    # 有路径部分，需要清理
                    endpoint_url_clean = f"{parsed.scheme}://{parsed.netloc}"
                    if endpoint_url != endpoint_url_clean:
                        print(f"⚠️  R2 endpoint_url包含额外路径，已自动清理")
                        print(f"   原始: {endpoint_url}")
                        print(f"   清理后: {endpoint_url_clean}")
                        endpoint_url = endpoint_url_clean
                
                if 'r2.cloudflarestorage.com' not in endpoint_url.lower():
                    print(f"⚠️  R2 endpoint_url格式可能不正确: {endpoint_url}")
                    print("   预期格式: https://<account-id>.r2.cloudflarestorage.com")
            
            try:
                r2_backend = S3Backend(
                    bucket_name=r2_config['bucket_name'],
                    aws_access_key_id=r2_config['access_key_id'],
                    aws_secret_access_key=r2_config['secret_access_key'],
                    region_name='auto',  # R2必须使用'auto'
                    endpoint_url=endpoint_url,
                    prefix=r2_config['prefix']
                )
                print(f"✓ R2后端初始化成功 (Bucket: {r2_config['bucket_name']}, Endpoint: {endpoint_url})")
                return r2_backend
            except ValueError as e:
                # 认证失败等配置错误
                print(f"⚠️  R2后端创建失败: {str(e)}")
                print("   自动回退到database后端")
                db_config = fs_config['database']
                return DatabaseBackend(
                    db_url=db_config['db_url'],
                    echo=db_config['echo']
                )
            except Exception as e:
                # 其他错误（网络、权限等）
                print(f"⚠️  R2后端创建失败: {str(e)}")
                print("   自动回退到database后端")
                db_config = fs_config['database']
                return DatabaseBackend(
                    db_url=db_config['db_url'],
                    echo=db_config['echo']
                )
        
        elif backend_type == 'local':
            local_config = fs_config['local']
            return LocalFileSystemBackend(root_path=local_config['root_path'])
        
        else:
            raise ValueError(f"不支持的文件系统类型: {backend_type}")
    
    def read_file(self, file_path: str) -> str:
        """
        读取文件内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件内容
        """
        return self.filesystem.read(file_path)
    
    def write_file(self, file_path: str, content: str, create_dirs: bool = True) -> bool:
        """
        写入文件内容
        
        Args:
            file_path: 文件路径
            content: 文件内容
            create_dirs: 是否自动创建目录
            
        Returns:
            是否成功
        """
        return self.filesystem.write(file_path, content, create_dirs)
    
    def edit_file(self, file_path: str, old_string: str, new_string: str, count: int = 0) -> bool:
        """
        编辑文件内容（字符串替换）
        
        Args:
            file_path: 文件路径
            old_string: 要替换的旧字符串
            new_string: 替换后的新字符串
            count: 替换次数，0表示替换所有
            
        Returns:
            是否成功
        """
        return self.filesystem.edit(file_path, old_string, new_string, count)
    
    def search_files(self, pattern: str) -> List[str]:
        """
        搜索文件（支持通配符）
        
        Args:
            pattern: 搜索模式，支持 *, ?, **
            
        Returns:
            匹配的文件路径列表
        """
        return self.filesystem.glob(pattern)
    
    def search_content(self, pattern: str, file_path: Optional[str] = None, case_sensitive: bool = True) -> List[Dict[str, Any]]:
        """
        搜索文件内容（支持正则表达式）
        
        Args:
            pattern: 搜索模式（正则表达式）
            file_path: 指定文件路径，None表示搜索所有文件
            case_sensitive: 是否区分大小写
            
        Returns:
            匹配结果列表
        """
        return self.filesystem.grep(pattern, file_path, case_sensitive)
    
    def list_directory(self, dir_path: str = '/') -> List[Dict[str, Any]]:
        """
        列出目录内容
        
        Args:
            dir_path: 目录路径
            
        Returns:
            目录内容列表
        """
        return self.filesystem.list_directory(dir_path)
    
    def file_exists(self, path: str) -> bool:
        """
        检查文件是否存在
        
        Args:
            path: 路径
            
        Returns:
            是否存在
        """
        return self.filesystem.exists(path)
    
    def is_file(self, path: str) -> bool:
        """
        检查路径是否为文件
        
        Args:
            path: 路径
            
        Returns:
            是否为文件
        """
        return self.filesystem.is_file(path)
    
    def is_directory(self, path: str) -> bool:
        """
        检查路径是否为目录
        
        Args:
            path: 路径
            
        Returns:
            是否为目录
        """
        return self.filesystem.is_directory(path)
    
    def delete_file(self, path: str, recursive: bool = False) -> bool:
        """
        删除文件或目录
        
        Args:
            path: 路径
            recursive: 删除目录时是否递归删除
            
        Returns:
            是否成功
        """
        return self.filesystem.delete(path, recursive)


# 全局工具实例（从配置创建）
_filesystem_tool = None


def get_filesystem_tool() -> FileSystemTool:
    """
    获取全局文件系统工具实例
    
    Returns:
        FileSystemTool实例
    """
    global _filesystem_tool
    if _filesystem_tool is None:
        _filesystem_tool = FileSystemTool()
    return _filesystem_tool


# 便捷函数（供Agent直接调用）
def read_file(file_path: str) -> str:
    """读取文件"""
    return get_filesystem_tool().read_file(file_path)


def write_file(file_path: str, content: str, create_dirs: bool = True) -> bool:
    """写入文件"""
    return get_filesystem_tool().write_file(file_path, content, create_dirs)


def edit_file(file_path: str, old_string: str, new_string: str, count: int = 0) -> bool:
    """编辑文件"""
    return get_filesystem_tool().edit_file(file_path, old_string, new_string, count)


def search_files(pattern: str) -> List[str]:
    """搜索文件"""
    return get_filesystem_tool().search_files(pattern)


def search_content(pattern: str, file_path: Optional[str] = None, case_sensitive: bool = True) -> List[Dict[str, Any]]:
    """搜索内容"""
    return get_filesystem_tool().search_content(pattern, file_path, case_sensitive)


def list_directory(dir_path: str = '/') -> List[Dict[str, Any]]:
    """列出目录"""
    return get_filesystem_tool().list_directory(dir_path)


def file_exists(path: str) -> bool:
    """检查文件是否存在"""
    return get_filesystem_tool().file_exists(path)


def is_file(path: str) -> bool:
    """检查是否为文件"""
    return get_filesystem_tool().is_file(path)


def is_directory(path: str) -> bool:
    """检查是否为目录"""
    return get_filesystem_tool().is_directory(path)


def delete_file(path: str, recursive: bool = False) -> bool:
    """删除文件"""
    return get_filesystem_tool().delete_file(path, recursive)
