"""
S3存储后端实现
使用boto3操作AWS S3存储
支持 boto3 >= 1.26.0
"""
import re
import os
import sys
from typing import List, Dict, Any, Optional
from pathlib import Path

from .base import FileSystemBackend

try:
    import boto3
    from botocore.exceptions import ClientError
    BOTO3_AVAILABLE = True
    # 检查 boto3 版本
    try:
        boto3_version = tuple(map(int, boto3.__version__.split('.')[:3]))
        MIN_BOTO3_VERSION = (1, 26, 0)
        if boto3_version < MIN_BOTO3_VERSION:
            import warnings
            warnings.warn(
                f"boto3版本 {boto3.__version__} 低于推荐版本 {'.'.join(map(str, MIN_BOTO3_VERSION))}，"
                "建议升级: pip install --upgrade boto3",
                UserWarning
            )
    except (AttributeError, ValueError):
        pass  # 无法解析版本，继续使用
except ImportError:
    BOTO3_AVAILABLE = False


class S3Backend(FileSystemBackend):
    """
    S3存储后端（支持AWS S3和S3兼容服务如Cloudflare R2）
    
    支持的服务：
    - AWS S3: 标准AWS S3存储
    - Cloudflare R2: S3兼容的对象存储，需要提供endpoint_url
    """
    
    def __init__(self, bucket_name: str, 
                 aws_access_key_id: Optional[str] = None,
                 aws_secret_access_key: Optional[str] = None,
                 region_name: Optional[str] = None,
                 endpoint_url: Optional[str] = None,
                 prefix: str = ''):
        """
        初始化S3后端
        
        Args:
            bucket_name: S3存储桶名称
            aws_access_key_id: 访问密钥ID（AWS S3或R2的Access Key）
            aws_secret_access_key: 密钥（AWS S3或R2的Secret Key）
            region_name: 区域（AWS S3使用如'us-east-1'，R2使用'auto'）
            endpoint_url: S3兼容服务的endpoint URL（R2必需，格式：https://xxx.r2.cloudflarestorage.com）
            prefix: S3对象键前缀（可选，用于模拟目录结构）
        """
        if not BOTO3_AVAILABLE:
            raise ImportError("boto3未安装，请运行: pip install boto3")
        
        self.bucket_name = bucket_name
        self.prefix = prefix.rstrip('/') + '/' if prefix else ''
        self.endpoint_url = endpoint_url
        self.is_r2 = endpoint_url and 'r2.cloudflarestorage.com' in endpoint_url.lower()
        
        # 构建客户端配置
        client_config = {
            'aws_access_key_id': aws_access_key_id,
            'aws_secret_access_key': aws_secret_access_key,
        }
        
        # 如果提供了endpoint_url（如R2），需要设置
        if endpoint_url:
            client_config['endpoint_url'] = endpoint_url
            # R2需要region设置为'auto'
            if self.is_r2 and not region_name:
                region_name = 'auto'
        
        if region_name:
            client_config['region_name'] = region_name
        
        # 初始化S3客户端
        self.s3_client = boto3.client('s3', **client_config)
    
    def _get_s3_key(self, path: str) -> str:
        """将文件路径转换为S3对象键"""
        path = self.normalize_path(path)
        # 移除开头的/
        if path.startswith('/'):
            path = path[1:]
        return self.prefix + path
    
    def _list_objects(self, prefix: str = '') -> List[Dict]:
        """
        列出S3对象
        
        Args:
            prefix: 对象键前缀（不包括self.prefix）
            
        Returns:
            对象列表，每个对象包含 Key、Size、LastModified 等信息
        """
        try:
            # 构建完整的S3前缀（self.prefix + prefix）
            s3_prefix = self.prefix + prefix.lstrip('/')
            
            # 使用 list_objects_v2（推荐，支持分页和更多功能）
            paginator = self.s3_client.get_paginator('list_objects_v2')
            
            # 构建分页参数
            paginate_params = {
                'Bucket': self.bucket_name,
            }
            if s3_prefix:
                paginate_params['Prefix'] = s3_prefix
            
            pages = paginator.paginate(**paginate_params)
            
            objects = []
            for page in pages:
                if 'Contents' in page:
                    objects.extend(page['Contents'])
            return objects
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            # NoSuchBucket 等错误应该抛出，而不是静默返回空列表
            if error_code in ('NoSuchBucket', 'AccessDenied'):
                raise
            # 其他错误（如NoSuchKey）返回空列表
            return []
    
    def read(self, file_path: str) -> str:
        s3_key = self._get_s3_key(file_path)
        
        try:
            response = self.s3_client.get_object(Bucket=self.bucket_name, Key=s3_key)
            # 使用上下文管理器确保资源正确释放（boto3 1.26.0+ 最佳实践）
            with response['Body'] as body:
                content = body.read()
            return content.decode('utf-8')
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code == 'NoSuchKey':
                raise FileNotFoundError(f"文件不存在: {file_path}")
            raise
    
    def write(self, file_path: str, content: str, create_dirs: bool = True) -> bool:
        s3_key = self._get_s3_key(file_path)
        
        try:
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=content.encode('utf-8'),
                ContentType='text/plain; charset=utf-8'
            )
            return True
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            if error_code in ('InvalidAccessKeyId', 'SignatureDoesNotMatch'):
                raise ValueError(
                    f"S3认证失败 ({error_code}): {error_msg}\n"
                    "请检查AWS_ACCESS_KEY_ID和AWS_SECRET_ACCESS_KEY是否正确，"
                    "或切换到其他后端类型（database/local）"
                )
            raise Exception(f"S3写入失败 ({error_code}): {error_msg}")
    
    def edit(self, file_path: str, old_string: str, new_string: str, count: int = 0) -> bool:
        content = self.read(file_path)
        
        if count == 0:
            new_content = content.replace(old_string, new_string)
        else:
            new_content = content.replace(old_string, new_string, count)
        
        return self.write(file_path, new_content, create_dirs=False)
    
    def glob(self, pattern: str) -> List[str]:
        # 保存原始模式用于检查（normalize_path会改变模式）
        original_pattern = pattern
        pattern = self.normalize_path(pattern)
        
        # 转换为正则表达式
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
        
        # 列出所有对象
        objects = self._list_objects()
        matched_paths = []
        
        try:
            regex = re.compile(regex_pattern)
            for obj in objects:
                key = obj['Key']
                # 移除前缀
                if self.prefix and key.startswith(self.prefix):
                    key = key[len(self.prefix):]
                # 添加前导/
                path = '/' + key
                if regex.match(path):
                    matched_paths.append(path)
        except re.error:
            # 如果正则表达式有错误，返回空列表
            return []
        
        return sorted(matched_paths)
    
    def grep(self, pattern: str, file_path: Optional[str] = None, case_sensitive: bool = True) -> List[Dict[str, Any]]:
        flags = 0 if case_sensitive else re.IGNORECASE
        regex = re.compile(pattern, flags)
        
        if file_path:
            file_paths = [self.normalize_path(file_path)]
        else:
            # 获取所有文件路径
            objects = self._list_objects()
            file_paths = []
            for obj in objects:
                key = obj['Key']
                if self.prefix and key.startswith(self.prefix):
                    key = key[len(self.prefix):]
                file_paths.append('/' + key)
        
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
            except FileNotFoundError:
                continue
        
        return results
    
    def list_directory(self, dir_path: str = '/') -> List[Dict[str, Any]]:
        dir_path = self.normalize_path(dir_path)
        # 构建S3对象键前缀（不包括self.prefix）
        s3_prefix = dir_path.lstrip('/') + '/' if dir_path != '/' else ''
        
        # 列出对象（_list_objects会自动加上self.prefix）
        objects = self._list_objects(s3_prefix)
        
        # 提取目录和文件
        items = {}
        for obj in objects:
            key = obj['Key']
            # 移除S3 prefix
            if self.prefix and key.startswith(self.prefix):
                key = key[len(self.prefix):]
            
            # 移除目录前缀部分
            if s3_prefix and key.startswith(s3_prefix):
                relative_path = key[len(s3_prefix):]
            else:
                relative_path = key
            
            if not relative_path:
                continue
            
            # 获取第一级名称
            parts = relative_path.split('/')
            name = parts[0]
            
            if name not in items:
                # 构建完整路径
                if dir_path == '/':
                    full_path = '/' + name
                else:
                    full_path = dir_path.rstrip('/') + '/' + name
                
                if len(parts) > 1:
                    # 这是一个目录
                    items[name] = {
                        'name': name,
                        'path': full_path,
                        'is_directory': True,
                        'size': 0
                    }
                else:
                    # 这是一个文件
                    items[name] = {
                        'name': name,
                        'path': full_path,
                        'is_directory': False,
                        'size': obj.get('Size', 0)
                    }
        
        return list(items.values())
    
    def exists(self, path: str) -> bool:
        s3_key = self._get_s3_key(path)
        
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except ClientError:
            # 检查是否是目录（通过列出对象）
            prefix = self._get_s3_key(path).rstrip('/') + '/'
            objects = self._list_objects(prefix.rstrip('/'))
            return len(objects) > 0
    
    def is_file(self, path: str) -> bool:
        s3_key = self._get_s3_key(path)
        
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except ClientError:
            return False
    
    def is_directory(self, path: str) -> bool:
        if path == '/':
            return True
        
        # 检查路径是否存在且是目录（通过检查是否有子对象）
        path_key = self._get_s3_key(path)
        # 如果路径本身是一个对象，则不是目录
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=path_key)
            return False  # 是文件
        except ClientError:
            # 检查是否有子对象（目录）
            prefix = path_key.rstrip('/') + '/'
            objects = self._list_objects(prefix.rstrip('/'))
            return len(objects) > 0
    
    def delete(self, path: str, recursive: bool = False) -> bool:
        s3_key = self._get_s3_key(path)
        
        # 检查是否是目录
        prefix = s3_key.rstrip('/') + '/'
        objects = self._list_objects(prefix.rstrip('/'))
        
        if objects:
            # 这是一个目录
            if not recursive:
                raise ValueError(f"目录不为空，无法删除: {path}")
            
            # 批量删除（使用 delete_objects 更高效，boto3 1.26.0+ 支持）
            # 每次最多删除1000个对象（S3限制）
            keys_to_delete = [{'Key': obj['Key']} for obj in objects]
            
            for i in range(0, len(keys_to_delete), 1000):
                batch = keys_to_delete[i:i + 1000]
                try:
                    self.s3_client.delete_objects(
                        Bucket=self.bucket_name,
                        Delete={'Objects': batch}
                    )
                except ClientError as e:
                    error_code = e.response.get('Error', {}).get('Code', '')
                    if error_code != 'NoSuchKey':
                        raise
        else:
            # 这是一个文件
            try:
                self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)
            except ClientError as e:
                error_code = e.response.get('Error', {}).get('Code', '')
                if error_code == 'NoSuchKey':
                    raise FileNotFoundError(f"文件不存在: {path}")
                raise
        
        return True
