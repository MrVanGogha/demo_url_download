import requests
import subprocess
import json

url = "https://media.xyzcdn.net/626b46ea9cbbf0451cf5a962/ludOBUWHSc2Y_GA47pSOwlGC8JPS.m4a"

# 1. 获取文件大小 (通过 HTTP 头，不需要下载整个文件)
try:
    response = requests.head(url)
    # Content-Length 单位是字节
    file_size_bytes = int(response.headers.get('Content-Length', 0))
    file_size_mb = file_size_bytes / (1024 * 1024)
    print(f"文件大小: {file_size_mb:.2f} MB")
except Exception as e:
    print(f"获取大小失败: {e}")

# 2. 获取时长 (推荐使用 ffprobe，需要安装 ffmpeg)
try:
    # 构建命令
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        url
    ]
    # 执行命令
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    data = json.loads(result.stdout)
    
    duration = float(data['format']['duration'])
    print(f"音频时长: {duration:.2f} 秒")
except Exception as e:
    print(f"获取时长失败 (请确保已安装 ffmpeg): {e}")