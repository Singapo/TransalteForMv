import os
import re
from typing import List, Dict, Any
import logging

# 初始化模块级日志记录器
logger = logging.getLogger(__name__)


class SubtitleManager:
    """字幕管理器，处理字幕的加载、保存和格式化"""

    def __init__(self):
        pass

    def load_srt(self, file_path: str) -> List[Dict[str, Any]]:
        """
        加载SRT字幕文件

        Args:
            file_path: SRT文件路径

        Returns:
            List[Dict]: 字幕列表
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"字幕文件不存在: {file_path}")

        subtitles: List[Dict[str, Any]] = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 分割字幕块
            subtitle_blocks = re.split(r'\n\s*\n', content.strip())

            for block in subtitle_blocks:
                if not block.strip():
                    continue

                lines = block.strip().split('\n')
                if len(lines) < 3:
                    continue

                try:
                    # 解析序号
                    index = int(lines[0])

                    # 解析时间
                    time_line = lines[1]
                    start_time, end_time = self._parse_srt_time(time_line)

                    # 解析文本
                    text = '\n'.join(lines[2:])

                    subtitle = {
                        'index': index,
                        'start': start_time,
                        'end': end_time,
                        'text': text,
                        'confidence': 1.0  # SRT文件默认置信度为1.0
                    }

                    subtitles.append(subtitle)

                except (ValueError, IndexError) as e:
                    logger.exception(f"解析字幕块失败: {block[:50]}... - {e}")
                    continue

            logger.info(f"成功加载 {len(subtitles)} 条字幕")
            return subtitles

        except Exception as e:
            logger.exception(f"加载SRT文件失败: {e}")
            raise

    def save_srt(self, subtitles: List[Dict[str, Any]], file_path: str) -> bool:
        """
        保存字幕为SRT格式

        Args:
            subtitles: 字幕列表
            file_path: 输出文件路径

        Returns:
            bool: 保存是否成功
        """
        if not subtitles:
            logger.warning("没有字幕数据可保存")
            return False

        try:
            # 确保输出目录存在
            output_dir = os.path.dirname(file_path)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)

            with open(file_path, 'w', encoding='utf-8') as f:
                for i, subtitle in enumerate(subtitles, 1):
                    # 写入序号
                    f.write(f"{i}\n")

                    # 写入时间
                    start_time = self.format_time(subtitle['start'])
                    end_time = self.format_time(subtitle['end'])
                    f.write(f"{start_time} --> {end_time}\n")

                    # 写入文本
                    f.write(f"{subtitle['text']}\n")

                    # 写入空行（除了最后一个）
                    if i < len(subtitles):
                        f.write("\n")

            logger.info(f"成功保存 {len(subtitles)} 条字幕到: {file_path}")
            return True

        except Exception as e:
            logger.exception(f"保存SRT文件失败: {e}")
            return False

    def format_time(self, seconds: float) -> str:
        """
        格式化时间为SRT格式 (HH:MM:SS,mmm)

        Args:
            seconds: 秒数

        Returns:
            str: 格式化的时间字符串
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        milliseconds = int((seconds % 1) * 1000)

        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

    def _parse_srt_time(self, time_line: str) -> tuple:
        """
        解析SRT时间行

        Args:
            time_line: 时间行字符串 (例如: "00:01:30,500 --> 00:01:35,000")

        Returns:
            tuple: (开始时间秒数, 结束时间秒数)
        """
        # 匹配时间格式
        time_pattern = r'(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})'
        match = re.match(time_pattern, time_line)

        if not match:
            raise ValueError(f"无效的时间格式: {time_line}")

        groups = match.groups()

        # 解析开始时间
        start_hours, start_minutes, start_seconds, start_ms = map(int, groups[:4])
        start_time = start_hours * 3600 + start_minutes * 60 + start_seconds + start_ms / 1000

        # 解析结束时间
        end_hours, end_minutes, end_seconds, end_ms = map(int, groups[4:])
        end_time = end_hours * 3600 + end_minutes * 60 + end_seconds + end_ms / 1000

        return start_time, end_time

    def merge_subtitles(self, subtitles1: List[Dict[str, Any]],
                         subtitles2: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        合并两个字幕列表（例如原文和翻译）

        Args:
            subtitles1: 第一个字幕列表
            subtitles2: 第二个字幕列表

        Returns:
            List[Dict]: 合并后的字幕列表
        """
        merged: List[Dict[str, Any]] = []

        # 确保两个列表长度相同
        min_length = min(len(subtitles1), len(subtitles2))

        for i in range(min_length):
            sub1 = subtitles1[i]
            sub2 = subtitles2[i]

            merged_subtitle = {
                'start': sub1['start'],
                'end': sub1['end'],
                'text': f"{sub1['text']}\n{sub2['text']}",
                'original_text': sub1['text'],
                'translated_text': sub2['text'],
                'confidence': min(sub1.get('confidence', 1.0), sub2.get('confidence', 1.0))
            }

            merged.append(merged_subtitle)

        return merged

    def filter_subtitles(self, subtitles: List[Dict[str, Any]],
                         min_duration: float = 0.5,
                         max_duration: float = 10.0,
                         min_confidence: float = 0.0) -> List[Dict[str, Any]]:
        """
        过滤字幕

        Args:
            subtitles: 字幕列表
            min_duration: 最小持续时间
            max_duration: 最大持续时间
            min_confidence: 最小置信度

        Returns:
            List[Dict]: 过滤后的字幕列表
        """
        filtered: List[Dict[str, Any]] = []

        for subtitle in subtitles:
            duration = subtitle['end'] - subtitle['start']
            confidence = subtitle.get('confidence', 1.0)

            # 检查持续时间和置信度
            if (min_duration <= duration <= max_duration and
                    confidence >= min_confidence and
                    subtitle['text'].strip()):
                filtered.append(subtitle)

        return filtered

    def adjust_timing(self, subtitles: List[Dict[str, Any]],
                      offset: float = 0.0,
                      speed_factor: float = 1.0) -> List[Dict[str, Any]]:
        """
        调整字幕时间

        Args:
            subtitles: 字幕列表
            offset: 时间偏移（秒）
            speed_factor: 速度因子（1.0为正常速度）

        Returns:
            List[Dict]: 调整后的字幕列表
        """
        adjusted: List[Dict[str, Any]] = []

        for subtitle in subtitles:
            adjusted_subtitle = subtitle.copy()

            # 应用速度因子和偏移
            adjusted_subtitle['start'] = subtitle['start'] / speed_factor + offset
            adjusted_subtitle['end'] = subtitle['end'] / speed_factor + offset

            # 确保时间不为负数
            adjusted_subtitle['start'] = max(0, adjusted_subtitle['start'])
            adjusted_subtitle['end'] = max(adjusted_subtitle['start'] + 0.1, adjusted_subtitle['end'])

            adjusted.append(adjusted_subtitle)

        return adjusted

    def export_to_txt(self, subtitles: List[Dict[str, Any]], file_path: str) -> bool:
        """
        导出字幕为纯文本格式

        Args:
            subtitles: 字幕列表
            file_path: 输出文件路径

        Returns:
            bool: 导出是否成功
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                for subtitle in subtitles:
                    f.write(f"{subtitle['text']}\n")

            logger.info(f"成功导出文本到: {file_path}")
            return True

        except Exception as e:
            logger.exception(f"导出文本失败: {e}")
            return False

    def get_subtitle_stats(self, subtitles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        获取字幕统计信息

        Args:
            subtitles: 字幕列表

        Returns:
            Dict: 统计信息
        """
        if not subtitles:
            return {}

        total_duration = subtitles[-1]['end'] - subtitles[0]['start']
        total_chars = sum(len(sub['text']) for sub in subtitles)
        avg_confidence = sum(sub.get('confidence', 1.0) for sub in subtitles) / len(subtitles)

        return {
            'total_subtitles': len(subtitles),
            'total_duration': total_duration,
            'total_characters': total_chars,
            'average_confidence': avg_confidence,
            'average_duration_per_subtitle': total_duration / len(subtitles),
            'characters_per_second': total_chars / total_duration if total_duration > 0 else 0
        }