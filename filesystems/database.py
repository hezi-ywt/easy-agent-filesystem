"""
数据库存储后端实现
使用SQLAlchemy存储文件系统，支持多种数据库类型
"""
import re
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
from contextlib import contextmanager
import sys
import os

# 添加父目录到路径
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool, StaticPool
from sqlalchemy.engine import Engine

from .base import FileSystemBackend
from .models import FileSystemNode, Base


class DatabaseConfig:
    """数据库配置类，统一管理数据库连接参数"""
    
    def __init__(
        self,
        db_url: str = "sqlite+pysqlite:///:memory:",
        echo: bool = False,
        pool_size: int = 5,
        max_overflow: int = 10,
        pool_timeout: int = 30,
        pool_recycle: int = 3600,
        pool_pre_ping: bool = True,
        connect_args: Optional[Dict] = None,
        engine_kwargs: Optional[Dict] = None
    ):
        """
        初始化数据库配置
        
        Args:
            db_url: 数据库连接URL
            echo: 是否打印SQL语句
            pool_size: 连接池大小
            max_overflow: 连接池最大溢出数
            pool_timeout: 连接超时时间（秒）
            pool_recycle: 连接回收时间（秒）
            pool_pre_ping: 连接前是否ping
            connect_args: 数据库特定的连接参数
            engine_kwargs: 额外的engine参数
        """
        self.db_url = db_url
        self.echo = echo
        self.pool_size = pool_size
        self.max_overflow = max_overflow
        self.pool_timeout = pool_timeout
        self.pool_recycle = pool_recycle
        self.pool_pre_ping = pool_pre_ping
        self.connect_args = connect_args or {}
        self.engine_kwargs = engine_kwargs or {}
    
    def get_engine_kwargs(self) -> Dict[str, Any]:
        """获取engine配置参数"""
        kwargs = {
            'echo': self.echo,
            'pool_pre_ping': self.pool_pre_ping,
        }
        
        # 根据数据库类型选择连接池策略
        if 'sqlite' in self.db_url.lower():
            # SQLite使用静态连接池或NullPool（内存数据库）
            if ':memory:' in self.db_url:
                kwargs['poolclass'] = StaticPool
                kwargs['connect_args'] = {'check_same_thread': False}
            else:
                kwargs['poolclass'] = QueuePool
                kwargs['pool_size'] = self.pool_size
                kwargs['max_overflow'] = self.max_overflow
                kwargs['pool_timeout'] = self.pool_timeout
                kwargs['pool_recycle'] = self.pool_recycle
                kwargs['connect_args'] = {'check_same_thread': False}
        else:
            # PostgreSQL, MySQL等使用连接池
            kwargs['poolclass'] = QueuePool
            kwargs['pool_size'] = self.pool_size
            kwargs['max_overflow'] = self.max_overflow
            kwargs['pool_timeout'] = self.pool_timeout
            kwargs['pool_recycle'] = self.pool_recycle
            if self.connect_args:
                kwargs['connect_args'] = self.connect_args
        
        # 合并额外的engine参数
        kwargs.update(self.engine_kwargs)
        
        return kwargs


class DatabaseBackend(FileSystemBackend):
    """
    数据库存储后端
    支持多种数据库类型：SQLite, PostgreSQL, MySQL, Oracle等
    """
    
    def __init__(
        self,
        db_url: Optional[str] = None,
        config: Optional[DatabaseConfig] = None,
        echo: bool = False,
        **kwargs
    ):
        """
        初始化数据库后端
        
        Args:
            db_url: 数据库连接URL（如果提供config则忽略）
            config: 数据库配置对象（优先级更高）
            echo: 是否打印SQL语句（如果提供config则忽略）
            **kwargs: 其他配置参数，会传递给DatabaseConfig
        
        数据库URL示例:
            SQLite内存: sqlite+pysqlite:///:memory:
            SQLite文件: sqlite+pysqlite:///./filesystem.db
            PostgreSQL: postgresql://user:pass@localhost/dbname
            MySQL: mysql+pymysql://user:pass@localhost/dbname
            Oracle: oracle+cx_oracle://user:pass@localhost:1521/dbname
        """
        # 优先使用config，否则使用参数构建config
        if config:
            self.config = config
        else:
            db_url = db_url or kwargs.pop('db_url', "sqlite+pysqlite:///:memory:")
            echo = echo or kwargs.pop('echo', False)
            self.config = DatabaseConfig(db_url=db_url, echo=echo, **kwargs)
        
        # 创建engine
        self.engine = self._create_engine()
        
        # 创建session工厂
        self.SessionLocal = sessionmaker(bind=self.engine, autocommit=False, autoflush=False)
        
        # 创建表结构（使用models中的Base）
        Base.metadata.create_all(self.engine)
        
        # 初始化根目录
        self._init_root()
    
    def _create_engine(self) -> Engine:
        """创建数据库engine"""
        try:
            engine = create_engine(self.config.db_url, **self.config.get_engine_kwargs())
            
            # 添加数据库特定的事件监听器
            if 'sqlite' in self.config.db_url.lower():
                # SQLite外键支持
                @event.listens_for(engine, "connect")
                def set_sqlite_pragma(dbapi_conn, connection_record):
                    cursor = dbapi_conn.cursor()
                    cursor.execute("PRAGMA foreign_keys=ON")
                    cursor.close()
            
            return engine
        except Exception as e:
            raise RuntimeError(f"创建数据库连接失败: {str(e)}")
    
    @contextmanager
    def get_session(self) -> Session:
        """
        获取数据库会话的上下文管理器
        自动处理事务提交和回滚
        
        Usage:
            with self.get_session() as session:
                # 使用session
                pass
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def _init_root(self):
        """初始化根目录"""
        with self.get_session() as session:
            root = session.query(FileSystemNode).filter_by(path='/').first()
            if not root:
                root = FileSystemNode(
                    name='',
                    path='/',
                    is_directory=True,
                    parent_id=None
                )
                session.add(root)
    
    def normalize_path(self, path: str) -> str:
        """标准化路径"""
        # 统一使用正斜杠
        path = path.replace('\\', '/')
        # 移除末尾的斜杠（根目录除外）
        if path != '/' and path.endswith('/'):
            path = path.rstrip('/')
        # 确保以/开头
        if not path.startswith('/'):
            path = '/' + path
        return path
    
    def split_path(self, path: str) -> tuple:
        """
        分割路径为目录和文件名
        
        Args:
            path: 完整路径
            
        Returns:
            (目录路径, 文件名)
        """
        path = self.normalize_path(path)
        if path == '/':
            return '/', ''
        # 移除开头的/，分割，然后过滤空字符串
        parts = [p for p in path.rstrip('/').split('/') if p]
        if len(parts) == 1:
            return '/', parts[0]
        dir_path = '/' + '/'.join(parts[:-1])
        filename = parts[-1]
        return dir_path, filename
    
    def _ensure_parent_directory(self, session: Session, dir_path: str) -> FileSystemNode:
        """确保父目录存在"""
        if dir_path == '/':
            return session.query(FileSystemNode).filter_by(path='/').first()
        
        dir_node = session.query(FileSystemNode).filter_by(path=dir_path).first()
        if dir_node:
            if not dir_node.is_directory:
                raise ValueError(f"路径 {dir_path} 已存在但不是目录")
            return dir_node
        
        parent_dir_path, dir_name = self.split_path(dir_path)
        parent_node = self._ensure_parent_directory(session, parent_dir_path)
        
        dir_node = FileSystemNode(
            name=dir_name,
            path=dir_path,
            is_directory=True,
            parent_id=parent_node.id
        )
        session.add(dir_node)
        session.flush()
        return dir_node
    
    def read(self, file_path: str) -> str:
        """读取文件内容"""
        with self.get_session() as session:
            file_path = self.normalize_path(file_path)
            node = session.query(FileSystemNode).filter_by(path=file_path).first()
            
            if not node:
                raise FileNotFoundError(f"文件不存在: {file_path}")
            
            if node.is_directory:
                raise ValueError(f"路径是目录而不是文件: {file_path}")
            
            return node.content or ""
    
    def write(self, file_path: str, content: str, create_dirs: bool = True) -> bool:
        """写入文件内容"""
        with self.get_session() as session:
            file_path = self.normalize_path(file_path)
            dir_path, filename = self.split_path(file_path)
            
            if create_dirs:
                self._ensure_parent_directory(session, dir_path)
            else:
                parent_dir = session.query(FileSystemNode).filter_by(path=dir_path).first()
                if not parent_dir or not parent_dir.is_directory:
                    raise ValueError(f"父目录不存在: {dir_path}")
            
            existing_node = session.query(FileSystemNode).filter_by(path=file_path).first()
            
            if existing_node:
                if existing_node.is_directory:
                    raise ValueError(f"路径是目录而不是文件: {file_path}")
                existing_node.content = content
                existing_node.size = len(content.encode('utf-8'))
                existing_node.updated_at = datetime.utcnow()
            else:
                parent_dir = session.query(FileSystemNode).filter_by(path=dir_path).first()
                new_file = FileSystemNode(
                    name=filename,
                    path=file_path,
                    is_directory=False,
                    content=content,
                    size=len(content.encode('utf-8')),
                    parent_id=parent_dir.id
                )
                session.add(new_file)
            
            return True
    
    def edit(self, file_path: str, old_string: str, new_string: str, count: int = 0) -> bool:
        """编辑文件内容"""
        with self.get_session() as session:
            file_path = self.normalize_path(file_path)
            node = session.query(FileSystemNode).filter_by(path=file_path).first()
            
            if not node:
                raise FileNotFoundError(f"文件不存在: {file_path}")
            
            if node.is_directory:
                raise ValueError(f"路径是目录而不是文件: {file_path}")
            
            content = node.content or ""
            
            if count == 0:
                new_content = content.replace(old_string, new_string)
            else:
                new_content = content.replace(old_string, new_string, count)
            
            node.content = new_content
            node.size = len(new_content.encode('utf-8'))
            node.updated_at = datetime.utcnow()
            
            return True
    
    def glob(self, pattern: str) -> List[str]:
        """文件搜索"""
        with self.get_session() as session:
            # 保存原始模式用于检查（normalize_path会改变模式）
            original_pattern = pattern
            pattern = self.normalize_path(pattern)
            
            # 处理递归匹配 **
            if '**' in pattern:
                # 检查原始模式是否以 **/ 开头（normalize_path会添加/）
                if original_pattern.startswith('**/') or pattern.startswith('/**/'):
                    # **/*.txt -> /(?:[^/]+/)*[^/]*\.txt
                    # 使用占位符避免替换冲突
                    # 先移除normalize_path添加的前导/
                    if pattern.startswith('/**/'):
                        pattern = pattern[1:]  # 移除前导/
                    regex_pattern = pattern.replace('**/', '__RECURSIVE_DIRS__', 1)
                    # 转义特殊字符
                    regex_pattern = regex_pattern.replace('.', r'\.')
                    # 处理 * (文件名匹配)
                    regex_pattern = regex_pattern.replace('*', r'[^/]*')
                    # 处理 ?
                    regex_pattern = regex_pattern.replace('?', r'.')
                    # 替换占位符为递归模式
                    regex_pattern = regex_pattern.replace('__RECURSIVE_DIRS__', r'(?:[^/]+/)*')
                    # 路径总是以/开头
                    regex_pattern = '/' + regex_pattern
                elif '/**/' in pattern:
                    # /home/**/*.txt -> /home/(?:[^/]+/)*[^/]*\.txt
                    # 使用占位符避免替换冲突
                    regex_pattern = pattern.replace('/**/', '__RECURSIVE_DIRS__', 1)
                    # 转义特殊字符
                    regex_pattern = regex_pattern.replace('.', r'\.')
                    # 处理 * (文件名匹配)
                    regex_pattern = regex_pattern.replace('*', r'[^/]*')
                    # 处理 ?
                    regex_pattern = regex_pattern.replace('?', r'.')
                    # 替换占位符为递归模式
                    regex_pattern = regex_pattern.replace('__RECURSIVE_DIRS__', r'(?:[^/]+/)*')
                else:
                    # 其他情况，将 ** 替换为临时标记
                    regex_pattern = pattern.replace('**', r'__RECURSIVE__')
                    # 转义特殊字符
                    regex_pattern = regex_pattern.replace('.', r'\.')
                    # 处理单个 * (匹配非路径分隔符的字符)
                    regex_pattern = regex_pattern.replace('*', r'[^/]*')
                    # 处理 ? (匹配单个字符)
                    regex_pattern = regex_pattern.replace('?', r'.')
                    # 将递归标记替换为正则表达式
                    regex_pattern = regex_pattern.replace('__RECURSIVE__', r'(?:[^/]+/)*')
            else:
                # 非递归模式
                regex_pattern = pattern.replace('.', r'\.')
                regex_pattern = regex_pattern.replace('*', r'[^/]*')
                regex_pattern = regex_pattern.replace('?', r'.')
            
            regex_pattern = '^' + regex_pattern + '$'
            
            all_nodes = session.query(FileSystemNode).filter_by(is_directory=False).all()
            
            matched_paths = []
            try:
                regex = re.compile(regex_pattern)
                for node in all_nodes:
                    if regex.match(node.path):
                        matched_paths.append(node.path)
            except re.error:
                # 如果正则表达式有错误，返回空列表
                return []
            
            return sorted(matched_paths)
    
    def grep(self, pattern: str, file_path: Optional[str] = None, case_sensitive: bool = True) -> List[Dict[str, Any]]:
        """内容搜索"""
        with self.get_session() as session:
            flags = 0 if case_sensitive else re.IGNORECASE
            regex = re.compile(pattern, flags)
            
            if file_path:
                file_path = self.normalize_path(file_path)
                nodes = session.query(FileSystemNode).filter_by(path=file_path, is_directory=False).all()
            else:
                nodes = session.query(FileSystemNode).filter_by(is_directory=False).all()
            
            results = []
            for node in nodes:
                content = node.content or ""
                lines = content.split('\n')
                
                for line_num, line in enumerate(lines, start=1):
                    matches = regex.finditer(line)
                    for match in matches:
                        results.append({
                            'file': node.path,
                            'line': line_num,
                            'content': line,
                            'match': match.group(),
                            'start': match.start(),
                            'end': match.end()
                        })
            
            return results
    
    def list_directory(self, dir_path: str = '/') -> List[Dict[str, Any]]:
        """列出目录内容"""
        with self.get_session() as session:
            dir_path = self.normalize_path(dir_path)
            dir_node = session.query(FileSystemNode).filter_by(path=dir_path).first()
            
            if not dir_node:
                raise FileNotFoundError(f"目录不存在: {dir_path}")
            
            if not dir_node.is_directory:
                raise ValueError(f"路径是文件而不是目录: {dir_path}")
            
            children = session.query(FileSystemNode).filter_by(parent_id=dir_node.id).all()
            
            return [child.to_dict() for child in children]
    
    def exists(self, path: str) -> bool:
        """检查路径是否存在"""
        with self.get_session() as session:
            path = self.normalize_path(path)
            node = session.query(FileSystemNode).filter_by(path=path).first()
            return node is not None
    
    def is_file(self, path: str) -> bool:
        """检查路径是否为文件"""
        with self.get_session() as session:
            path = self.normalize_path(path)
            node = session.query(FileSystemNode).filter_by(path=path).first()
            return node is not None and not node.is_directory
    
    def is_directory(self, path: str) -> bool:
        """检查路径是否为目录"""
        with self.get_session() as session:
            path = self.normalize_path(path)
            node = session.query(FileSystemNode).filter_by(path=path).first()
            return node is not None and node.is_directory
    
    def delete(self, path: str, recursive: bool = False) -> bool:
        """删除文件或目录"""
        with self.get_session() as session:
            path = self.normalize_path(path)
            node = session.query(FileSystemNode).filter_by(path=path).first()
            
            if not node:
                raise FileNotFoundError(f"路径不存在: {path}")
            
            if node.is_directory:
                children = session.query(FileSystemNode).filter_by(parent_id=node.id).all()
                if children and not recursive:
                    raise ValueError(f"目录不为空，无法删除: {path}")
                
                if recursive:
                    for child in children:
                        self._delete_recursive(session, child)
            
            session.delete(node)
            return True
    
    def _delete_recursive(self, session: Session, node: FileSystemNode):
        """递归删除节点及其子节点"""
        if node.is_directory:
            children = session.query(FileSystemNode).filter_by(parent_id=node.id).all()
            for child in children:
                self._delete_recursive(session, child)
        session.delete(node)
    
    def close(self):
        """关闭数据库连接"""
        if hasattr(self, 'engine'):
            self.engine.dispose()
    
    def __enter__(self):
        """上下文管理器入口"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()
        return False