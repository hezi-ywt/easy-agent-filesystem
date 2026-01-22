"""
文件系统工具使用示例
展示如何直接使用工具函数，无需Agent包装

配置方式：

1. 数据库后端（默认）：
   无需配置，直接使用

2. 本地文件系统：
   export FILESYSTEM_BACKEND_TYPE=local
   export FILESYSTEM_LOCAL_ROOT=./files

3. AWS S3：
   export FILESYSTEM_BACKEND_TYPE=s3
   export FILESYSTEM_S3_BUCKET=your-bucket
   export AWS_ACCESS_KEY_ID=your-key
   export AWS_SECRET_ACCESS_KEY=your-secret
   export AWS_REGION=us-east-1

4. Cloudflare R2：
   export FILESYSTEM_BACKEND_TYPE=r2
   export R2_BUCKET=your-bucket
   export R2_ACCESS_KEY_ID=your-key
   export R2_SECRET_ACCESS_KEY=your-secret
   export R2_ENDPOINT_URL=https://xxx.r2.cloudflarestorage.com
   或使用account_id自动构建：
   export R2_ACCOUNT_ID=your-account-id
"""
import os
# 确保使用数据库后端（如果环境变量中设置了S3/R2但凭证无效，可以取消下面的注释）
# os.environ['FILESYSTEM_BACKEND_TYPE'] = 'database'
# from filesystems import S3Backend
# 
# # 创建 R2 后端
# r2_backend = S3Backend(
#     bucket_name='your-r2-bucket-name',
#     aws_access_key_id='your-r2-access-key-id',
#     aws_secret_access_key='your-r2-secret-access-key',
#     endpoint_url='https://xxx.r2.cloudflarestorage.com',
#     region_name='auto',
#     prefix='filesystem/'
# )
# 
# # 创建工具实例
# _r2_tool = FileSystemTool(filesystem=r2_backend)
# 
# # 重写工具函数以使用 R2 后端
# def read_file(file_path: str) -> str:
#     return _r2_tool.read_file(file_path)
# 
# def write_file(file_path: str, content: str, create_dirs: bool = True) -> bool:
#     return _r2_tool.write_file(file_path, content, create_dirs)
# 
# def edit_file(file_path: str, old_string: str, new_string: str, count: int = 0) -> bool:
#     return _r2_tool.edit_file(file_path, old_string, new_string, count)
# 
# def search_files(pattern: str):
#     return _r2_tool.search_files(pattern)
# 
# def search_content(pattern: str, file_path=None, case_sensitive: bool = True):
#     return _r2_tool.search_content(pattern, file_path, case_sensitive)
# 
# def list_directory(dir_path: str = '/'):
#     return _r2_tool.list_directory(dir_path)
# 
# def file_exists(path: str) -> bool:
#     return _r2_tool.file_exists(path)
# 
# def is_file(path: str) -> bool:
#     return _r2_tool.is_file(path)
# 
# def is_directory(path: str) -> bool:
#     return _r2_tool.is_directory(path)
# 
# def delete_file(path: str, recursive: bool = False) -> bool:
#     return _r2_tool.delete_file(path, recursive)
# ==================================================

# 方式1：使用环境变量配置（默认）
# 如果使用方式2，请注释掉下面的导入
from filesystem_tool import (
    read_file, write_file, edit_file,
    search_files, search_content,
    list_directory, file_exists,
    is_file, is_directory, delete_file
)


def main():
    print("=" * 60)
    print("文件系统工具使用示例")
    print("=" * 60)
    
    # 1. 写入文件
    print("\n1. 写入文件")
    write_file("/home/user/test.txt", "Hello, World!\n这是第一行\n这是第二行")
    write_file("/home/user/readme.md", "# 项目说明\n\n这是一个测试项目。")
    print("✓ 已创建文件")
    
    # 2. 读取文件
    print("\n2. 读取文件")
    content = read_file("/home/user/test.txt")
    print(f"文件内容:\n{content}")
    
    # 3. 编辑文件
    print("\n3. 编辑文件")
    edit_file("/home/user/test.txt", "第一行", "第一行（已修改）")
    updated_content = read_file("/home/user/test.txt")
    print(f"编辑后的内容:\n{updated_content}")
    
    # 4. 文件搜索
    print("\n4. 文件搜索")
    txt_files = search_files("**/*.txt")
    print(f"所有.txt文件: {txt_files}")
    
    home_files = search_files("/home/user/*")
    print(f"/home/user/下的文件: {home_files}")
    
    # 5. 内容搜索
    print("\n5. 内容搜索")
    results = search_content("test", case_sensitive=False)
    print(f"搜索 'test' 的结果:")
    for result in results:
        print(f"  文件: {result['file']}, 行号: {result['line']}")
    
    # 6. 列出目录
    print("\n6. 列出目录")
    items = list_directory("/home/user")
    print(f"/home/user/ 目录内容:")
    for item in items:
        item_type = "目录" if item['is_directory'] else "文件"
        print(f"  [{item_type}] {item['name']}")
    
    # 7. 检查路径
    print("\n7. 检查路径")
    print(f"/home/user/test.txt 存在: {file_exists('/home/user/test.txt')}")
    print(f"/home/user/test.txt 是文件: {is_file('/home/user/test.txt')}")
    print(f"/home/user 是目录: {is_directory('/home/user')}")
    
    print("\n" + "=" * 60)
    print("示例完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
