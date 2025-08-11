import os
import subprocess
import shutil
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class AudioExtractor:
    """音频提取器，用于从视频文件中提取音频"""
    
    def __init__(self):
        self.ffmpeg_path = self._find_ffmpeg()
    
    def _find_ffmpeg(self) -> Optional[str]:
        """查找FFmpeg可执行文件"""
        # 首先检查PATH中是否有ffmpeg
        if shutil.which("ffmpeg"):
            return "ffmpeg"
        
        # 检查常见的安装路径
        common_paths = [
            "C:\\ffmpeg\\bin\\ffmpeg.exe",
            "C:\\Program Files\\ffmpeg\\bin\\ffmpeg.exe",
            "ffmpeg.exe"
        ]
        
        for path in common_paths:
            if os.path.exists(path):
                return path
        
        return None
    
    def check_ffmpeg_available(self) -> bool:
        """检查FFmpeg是否可用"""
        if not self.ffmpeg_path:
            return False
        
        try:
            result = subprocess.run(
                [self.ffmpeg_path, "-version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0
        except Exception:
            return False
    
    def extract_audio(self, video_path: str, output_path: str, 
                     sample_rate: int = 16000, fast_mode: bool = False) -> bool:
        """
        从视频中提取音频
        
        Args:
            video_path: 视频文件路径
            output_path: 输出音频文件路径
            sample_rate: 采样率
            fast_mode: 快速模式
        
        Returns:
            bool: 提取是否成功
        """
        if not self.check_ffmpeg_available():
            raise RuntimeError("FFmpeg不可用，请确保已正确安装FFmpeg")
        
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"视频文件不存在: {video_path}")
        
        # 确保输出目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        try:
            # 构建FFmpeg命令
            cmd = [
                self.ffmpeg_path,
                "-i", video_path,
                "-vn",  # 不处理视频
                "-acodec", "pcm_s16le",  # 音频编码
                "-ar", str(sample_rate),  # 采样率
                "-ac", "1",  # 单声道
                "-y",  # 覆盖输出文件
            ]
            
            if fast_mode:
                cmd.extend(["-preset", "ultrafast"])
            
            cmd.append(output_path)
            
            # 执行命令
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5分钟超时
            )
            
            if result.returncode == 0:
                return True
            else:
                logger.error(f"FFmpeg错误: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("音频提取超时")
            return False
        except Exception as e:
            logger.exception(f"音频提取失败: {e}")
            return False
    
    def get_audio_info(self, file_path: str) -> dict:
        """
        获取音频文件信息
        
        Args:
            file_path: 音频文件路径
        
        Returns:
            dict: 音频信息
        """
        if not self.check_ffmpeg_available():
            return {}
        
        try:
            cmd = [
                self.ffmpeg_path,
                "-i", file_path,
                "-hide_banner",
                "-f", "null", "-"
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            # 解析输出获取音频信息
            info = {}
            for line in result.stderr.split('\n'):
                if "Duration:" in line:
                    duration_str = line.split("Duration:")[1].split(",")[0].strip()
                    info['duration'] = duration_str
                elif "Audio:" in line:
                    info['audio_info'] = line.strip()
            
            return info
            
        except Exception as e:
            logger.exception(f"获取音频信息失败: {e}")
            return {}