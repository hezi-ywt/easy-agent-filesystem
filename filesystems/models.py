"""
文件系统数据库模型
使用SQLAlchemy模拟文件系统结构
"""
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

Base = declarative_base()


class FileSystemNode(Base):
    """文件系统节点模型 - 可以表示文件或目录"""
    __tablename__ = 'filesystem_nodes'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)  # 文件名或目录名
    path = Column(String(1000), unique=True, nullable=False, index=True)  # 完整路径
    is_directory = Column(Boolean, default=False, nullable=False)  # 是否为目录
    content = Column(Text, nullable=True)  # 文件内容（目录为空）
    parent_id = Column(Integer, ForeignKey('filesystem_nodes.id'), nullable=True)  # 父节点ID
    size = Column(Integer, default=0)  # 文件大小（字节）
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # 自引用关系
    parent = relationship('FileSystemNode', remote_side=[id], backref='children')
    
    def __repr__(self):
        node_type = "DIR" if self.is_directory else "FILE"
        return f"<FileSystemNode({node_type}): {self.path}>"
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'name': self.name,
            'path': self.path,
            'is_directory': self.is_directory,
            'content': self.content if not self.is_directory else None,
            'size': self.size,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'parent_id': self.parent_id
        }


class FileSystemDB:
    """文件系统数据库管理类"""
    
    def __init__(self, db_url="sqlite+pysqlite:///:memory:", echo=False):
        """
        初始化数据库连接
        
        Args:
            db_url: 数据库连接URL，默认为内存数据库
            echo: 是否打印SQL语句
        """
        self.engine = create_engine(db_url, echo=echo)
        self.SessionLocal = sessionmaker(bind=self.engine)
        Base.metadata.create_all(self.engine)
        self._init_root()
    
    def _init_root(self):
        """初始化根目录"""
        session = self.SessionLocal()
        try:
            root = session.query(FileSystemNode).filter_by(path='/').first()
            if not root:
                root = FileSystemNode(
                    name='',
                    path='/',
                    is_directory=True,
                    parent_id=None
                )
                session.add(root)
                session.commit()
        finally:
            session.close()
    
    def get_session(self):
        """获取数据库会话"""
        return self.SessionLocal()
    
    def normalize_path(self, path):
        """
        标准化路径
        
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
    
    def split_path(self, path):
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
