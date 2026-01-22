"""
本地文件系统后端实现
直接操作本地文件系统
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
import sys
import os
# 添加父目录到路径
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from .base import FileSystemBackend


class LocalFileSystemBackend(FileSystemBackend):
    """本地文件系统后端"""
    
    def __init__(self, root_path: str = '.'):
        """
        初始化本地文件系统后端
        
        Args:
            root_path: 根目录路径，默认为当前目录
        """
        self.root_path = Path(root_path).resolve()
        self.root_path.mkdir(parents=True, exist_ok=True)
    
    def _get_local_path(self, path: str) -> Path:
        """将虚拟路径转换为本地文件系统路径"""
        path = self.normalize_path(path)
        # 移除开头的/
        if path.startswith('/'):
            path = path[1:]
        
        # 处理路径遍历攻击
        local_path = self.root_path / path
        try:
            local_path = local_path.resolve()
            if not str(local_path).startswith(str(self.root_path.resolve())):
                raise ValueError(f"路径超出根目录: {path}")
        except (OSError, ValueError):
            raise ValueError(f"无效路径: {path}")
        
        return local_path
    
    def read(self, file_path: str) -> str:
        local_path = self._get_local_path(file_path)
        
        if not local_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        if local_path.is_dir():
            raise ValueError(f"路径是目录而不是文件: {file_path}")
        
        try:
            with open(local_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            raise ValueError(f"文件不是文本文件: {file_path}")
    
    def write(self, file_path: str, content: str, create_dirs: bool = True) -> bool:
        local_path = self._get_local_path(file_path)
        
        if create_dirs:
            local_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            if not local_path.parent.exists():
                raise ValueError(f"父目录不存在: {file_path}")
        
        with open(local_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return True
    
    def edit(self, file_path: str, old_string: str, new_string: str, count: int = 0) -> bool:
        content = self.read(file_path)
        
        if count == 0:
            new_content = content.replace(old_string, new_string)
        else:
            new_content = content.replace(old_string, new_string, count)
        
        return self.write(file_path, new_content, create_dirs=False)
    
    def glob(self, pattern: str) -> List[str]:
        pattern = self.normalize_path(pattern)
        
        # 使用pathlib的glob功能
        if pattern.startswith('/'):
            pattern = pattern[1:]
        
        # 处理**递归匹配
        if '**' in pattern:
            # 转换为pathlib的递归glob
            pattern_path = Path(pattern.replace('**', '*'))
            matches = list(self.root_path.rglob(str(pattern_path)))
        else:
            pattern_path = Path(pattern)
            matches = list(self.root_path.glob(str(pattern_path)))
        
        # 转换为虚拟路径
        matched_paths = []
        for match in matches:
            if match.is_file():
                relative = match.relative_to(self.root_path)
                virtual_path = '/' + str(relative).replace('\\', '/')
                matched_paths.append(virtual_path)
        
        return sorted(matched_paths)
    
    def grep(self, pattern: str, file_path: Optional[str] = None, case_sensitive: bool = True) -> List[Dict[str, Any]]:
        flags = 0 if case_sensitive else re.IGNORECASE
        regex = re.compile(pattern, flags)
        
        if file_path:
            file_paths = [file_path]
        else:
            # 获取所有文件
            file_paths = []
            for root, dirs, files in os.walk(self.root_path):
                for file in files:
                    file_path = Path(root) / file
                    relative = file_path.relative_to(self.root_path)
                    virtual_path = '/' + str(relative).replace('\\', '/')
                    file_paths.append(virtual_path)
        
        results = []
        for path in file_paths:
            try:
                content = self.read(path)
                lines = content.split('\n')
                
                for line_num, line in enumerate(lines, start=1):
                    matches = regex.finditer(line)
                    for match in matches:
                        results.append({
                            'file': path,
                            'line': line_num,
                            'content': line,
                            'match': match.group(),
                            'start': match.start(),
                            'end': match.end()
                        })
            except (FileNotFoundError, ValueError):
                continue
        
        return results
    
    def list_directory(self, dir_path: str = '/') -> List[Dict[str, Any]]:
        local_path = self._get_local_path(dir_path)
        
        if not local_path.exists():
            raise FileNotFoundError(f"目录不存在: {dir_path}")
        
        if not local_path.is_dir():
            raise ValueError(f"路径是文件而不是目录: {dir_path}")
        
        items = []
        for item in local_path.iterdir():
            relative = item.relative_to(self.root_path)
            virtual_path = '/' + str(relative).replace('\\', '/')
            
            items.append({
                'name': item.name,
                'path': virtual_path,
                'is_directory': item.is_dir(),
                'size': item.stat().st_size if item.is_file() else 0
            })
        
        return items
    
    def exists(self, path: str) -> bool:
        local_path = self._get_local_path(path)
        return local_path.exists()
    
    def is_file(self, path: str) -> bool:
        local_path = self._get_local_path(path)
        return local_path.is_file()
    
    def is_directory(self, path: str) -> bool:
        local_path = self._get_local_path(path)
        return local_path.is_dir()
    
    def delete(self, path: str, recursive: bool = False) -> bool:
        local_path = self._get_local_path(path)
        
        if not local_path.exists():
            raise FileNotFoundError(f"路径不存在: {path}")
        
        if local_path.is_dir():
            if not recursive:
                # 检查目录是否为空
                if any(local_path.iterdir()):
                    raise ValueError(f"目录不为空，无法删除: {path}")
            # 删除目录及其内容
            import shutil
            shutil.rmtree(local_path)
        else:
            # 删除文件
            local_path.unlink()
        
        return True
