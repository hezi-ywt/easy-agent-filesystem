"""
配置文件管理
支持从环境变量和.env文件读取配置
"""
import os
from typing import Optional, Dict, Any
from pathlib import Path


class Config:
    """配置管理类"""
    
    def __init__(self, env_file: Optional[str] = None):
        """
        初始化配置
        
        Args:
            env_file: .env文件路径，如果为None则自动查找
        """
        self.env_file = env_file or self._find_env_file()
        self._load_env_file()
    
    def _find_env_file(self) -> Optional[str]:
        """自动查找.env文件"""
        # 从当前目录开始向上查找
        current = Path.cwd()
        for parent in [current] + list(current.parents):
            env_file = parent / '.env'
            if env_file.exists():
                return str(env_file)
        return None
    
    def _load_env_file(self):
        """加载.env文件"""
        if self.env_file and os.path.exists(self.env_file):
            with open(self.env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip().strip('"').strip("'")
                        # 只设置未存在的环境变量
                        if key not in os.environ:
                            os.environ[key] = value
    
    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """
        获取配置值
        
        Args:
            key: 配置键
            default: 默认值
            
        Returns:
            配置值
        """
        return os.getenv(key, default)
    
    def get_bool(self, key: str, default: bool = False) -> bool:
        """获取布尔配置值"""
        value = self.get(key)
        if value is None:
            return default
        return value.lower() in ('true', '1', 'yes', 'on')
    
    def get_int(self, key: str, default: int = 0) -> int:
        """获取整数配置值"""
        value = self.get(key)
        if value is None:
            return default
        try:
            return int(value)
        except ValueError:
            return default
    
    def get_filesystem_config(self) -> Dict[str, Any]:
        """
        获取文件系统配置
        
        Returns:
            文件系统配置字典
        """
        # 检查是否是R2（通过endpoint_url判断）
        endpoint_url = self.get('FILESYSTEM_S3_ENDPOINT_URL') or self.get('R2_ENDPOINT_URL')
        is_r2 = endpoint_url and 'r2.cloudflarestorage.com' in endpoint_url.lower()
        
        # 如果是R2，自动设置region为auto
        region_name = self.get('AWS_REGION') or self.get('R2_REGION')
        if is_r2 and not region_name:
            region_name = 'auto'
        
        return {
            'backend_type': self.get('FILESYSTEM_BACKEND_TYPE', 'database'),
            'database': {
                'db_url': self.get('FILESYSTEM_DB_URL', 'sqlite+pysqlite:///:memory:'),
                'echo': self.get_bool('FILESYSTEM_DB_ECHO', False),
            },
            's3': {
                'bucket_name': self.get('FILESYSTEM_S3_BUCKET'),
                'aws_access_key_id': self.get('AWS_ACCESS_KEY_ID'),
                'aws_secret_access_key': self.get('AWS_SECRET_ACCESS_KEY'),
                'region_name': self.get('AWS_REGION'),
                'prefix': self.get('FILESYSTEM_S3_PREFIX', ''),
            },
            'r2': {
                'bucket_name': self.get('R2_BUCKET') or self.get('FILESYSTEM_R2_BUCKET'),
                'access_key_id': self.get('R2_ACCESS_KEY_ID') or self.get('FILESYSTEM_R2_ACCESS_KEY_ID'),
                'secret_access_key': self.get('R2_SECRET_ACCESS_KEY') or self.get('FILESYSTEM_R2_SECRET_ACCESS_KEY'),
                'endpoint_url': self.get('R2_ENDPOINT_URL') or self.get('FILESYSTEM_R2_ENDPOINT_URL'),
                'account_id': self.get('R2_ACCOUNT_ID') or self.get('FILESYSTEM_R2_ACCOUNT_ID'),
                'prefix': self.get('R2_PREFIX', '') or self.get('FILESYSTEM_R2_PREFIX', ''),
            },
            'local': {
                'root_path': self.get('FILESYSTEM_LOCAL_ROOT', '.'),
            }
        }


# 全局配置实例
config = Config()
