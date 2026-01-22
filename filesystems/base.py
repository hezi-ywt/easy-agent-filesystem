"""
文件系统后端抽象基类
定义统一的文件系统操作接口
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class FileSystemBackend(ABC):
    """文件系统后端抽象基类"""
    
    @abstractmethod
    def read(self, file_path: str) -> str:
        """
        读取文件内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件内容字符串
            
        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 路径是目录而不是文件
        """
        pass
    
    @abstractmethod
    def write(self, file_path: str, content: str, create_dirs: bool = True) -> bool:
        """
        写入文件内容（覆盖模式）
        
        Args:
            file_path: 文件路径
            content: 文件内容
            create_dirs: 如果父目录不存在是否自动创建
            
        Returns:
            是否成功写入
        """
        pass
    
    @abstractmethod
    def edit(self, file_path: str, old_string: str, new_string: str, count: int = 0) -> bool:
        """
        编辑文件内容（替换字符串）
        
        Args:
            file_path: 文件路径
            old_string: 要替换的旧字符串
            new_string: 替换后的新字符串
            count: 替换次数，0表示替换所有
            
        Returns:
            是否成功编辑
        """
        pass
    
    @abstractmethod
    def glob(self, pattern: str) -> List[str]:
        """
        文件搜索（支持通配符）
        
        Args:
            pattern: 搜索模式，支持 *、? 和 ** 通配符
            
        Returns:
            匹配的文件路径列表
        """
        pass
    
    @abstractmethod
    def grep(self, pattern: str, file_path: Optional[str] = None, case_sensitive: bool = True) -> List[Dict[str, Any]]:
        """
        内容搜索（支持正则表达式）
        
        Args:
            pattern: 搜索模式（正则表达式）
            file_path: 指定文件路径，如果为None则搜索所有文件
            case_sensitive: 是否区分大小写
            
        Returns:
            匹配结果列表
        """
        pass
    
    @abstractmethod
    def list_directory(self, dir_path: str = '/') -> List[Dict[str, Any]]:
        """
        列出目录内容
        
        Args:
            dir_path: 目录路径，默认为根目录
            
        Returns:
            目录内容列表
        """
        pass
    
    @abstractmethod
    def exists(self, path: str) -> bool:
        """
        检查路径是否存在
        
        Args:
            path: 路径
            
        Returns:
            是否存在
        """
        pass
    
    @abstractmethod
    def is_file(self, path: str) -> bool:
        """
        检查路径是否为文件
        
        Args:
            path: 路径
            
        Returns:
            是否为文件
        """
        pass
    
    @abstractmethod
    def is_directory(self, path: str) -> bool:
        """
        检查路径是否为目录
        
        Args:
            path: 路径
            
        Returns:
            是否为目录
        """
        pass
    
    @abstractmethod
    def delete(self, path: str, recursive: bool = False) -> bool:
        """
        删除文件或目录
        
        Args:
            path: 路径
            recursive: 删除目录时是否递归删除子项
            
        Returns:
            是否成功删除
        """
        pass
    
    def normalize_path(self, path: str) -> str:
        """
        标准化路径（默认实现，子类可以覆盖）
        
        Args:
            path: 原始路径
            
        Returns:
            标准化后的路径
        """
        # 统一使用正斜杠
        path = path.replace('\\', '/')
        # 移除末尾的斜杠（根目录除外）
        if path != '/' and path.endswith('/'):
            path = path.rstrip('/')
        # 确保以/开头
        if not path.startswith('/'):
            path = '/' + path
        return path
