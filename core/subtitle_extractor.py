import whisper
import torch
import os
from typing import List, Dict, Any, Optional
import re
import logging

# 初始化模块级日志记录器
logger = logging.getLogger(__name__)

class SubtitleExtractor:
    """字幕提取器，使用Whisper进行语音识别"""
    
    def __init__(self, config):
        self.config = config
        self.model = None
        self.current_model_name = None
        
        # 质量模式映射
        self.quality_modes = {
            "fast": "tiny",
            "balanced": "base", 
            "good": "small",
            "best": "medium"
        }
    
    def load_model(self, model_name: str = "base") -> bool:
        """
        加载Whisper模型
        
        Args:
            model_name: 模型名称 (tiny, base, small, medium, large)
        
        Returns:
            bool: 加载是否成功
        """
        try:
            if self.current_model_name == model_name and self.model is not None:
                return True
            
            logger.info(f"正在加载Whisper模型: {model_name}")
            
            # 检查设备
            whisper_config = self.config.get('whisper', {})
            device = whisper_config.get('device', 'cpu')
            if device == 'auto':
                device = 'cuda' if torch.cuda.is_available() else 'cpu'
            
            self.model = whisper.load_model(model_name, device=device)
            self.current_model_name = model_name
            
            logger.info(f"模型加载成功: {model_name} (设备: {device})")
            return True
            
        except Exception as e:
            logger.exception(f"模型加载失败: {e}")
            return False
    
    def extract_subtitle_with_quality_options(self, audio_path: str, 
                                            language: str = "ja", 
                                            quality_mode: str = "balanced") -> List[Dict[str, Any]]:
        """
        根据质量模式提取字幕
        
        Args:
            audio_path: 音频文件路径
            language: 语言代码
            quality_mode: 质量模式 (fast, balanced, good, best)
        
        Returns:
            List[Dict]: 字幕列表
        """
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")
        
        # 获取对应的模型名称
        model_name = self.quality_modes.get(quality_mode, "base")
        
        # 加载模型
        if not self.load_model(model_name):
            raise RuntimeError(f"无法加载模型: {model_name}")
        
        try:
            logger.info(f"开始提取字幕 (模式: {quality_mode}, 模型: {model_name})")
            
            # 执行语音识别
            whisper_cfg = self.config.get('whisper', {})
            use_word_ts = whisper_cfg.get('word_timestamps', False)
            result = self.model.transcribe(
                audio_path,
                language=language,
                verbose=True,
                word_timestamps=use_word_ts
            )
            
            # 处理结果
            subtitles = self._process_whisper_result(result)
            
            # 如果启用了句子分割，进行优化
            whisper_config = self.config.get('whisper', {})
            if whisper_config.get('enable_sentence_split', True):
                subtitles = self._optimize_sentences(subtitles)
            
            logger.info(f"字幕提取完成，共 {len(subtitles)} 条")
            return subtitles
            
        except Exception as e:
            logger.exception(f"字幕提取失败: {e}")
            raise
    
    def _process_whisper_result(self, result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """处理Whisper识别结果"""
        subtitles = []
        
        for segment in result.get('segments', []):
            subtitle = {
                'start': segment['start'],
                'end': segment['end'],
                'text': segment['text'].strip(),
                'confidence': segment.get('avg_logprob', 0.0)
            }
            
            if subtitle['text']:  # 只添加非空字幕
                subtitles.append(subtitle)
        
        return subtitles
    
    def _optimize_sentences(self, subtitles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """优化句子分割"""
        if not subtitles:
            return subtitles
        
        whisper_config = self.config.get('whisper', {})
        max_duration = whisper_config.get('max_sentence_duration', 8.0)
        max_chars = whisper_config.get('max_sentence_chars', 50)
        
        optimized = []
        current_subtitle = None
        
        for subtitle in subtitles:
            if current_subtitle is None:
                current_subtitle = subtitle.copy()
                continue
            
            # 检查是否可以合并
            combined_duration = subtitle['end'] - current_subtitle['start']
            combined_text = current_subtitle['text'] + ' ' + subtitle['text']
            
            can_merge = (
                combined_duration <= max_duration and
                len(combined_text) <= max_chars and
                not self._is_sentence_end(current_subtitle['text'])
            )
            
            if can_merge:
                # 合并字幕
                current_subtitle['end'] = subtitle['end']
                current_subtitle['text'] = combined_text
                current_subtitle['confidence'] = min(
                    current_subtitle['confidence'], 
                    subtitle['confidence']
                )
            else:
                # 添加当前字幕，开始新的
                optimized.append(current_subtitle)
                current_subtitle = subtitle.copy()
        
        # 添加最后一个字幕
        if current_subtitle:
            optimized.append(current_subtitle)
        
        return optimized
    
    def _is_sentence_end(self, text: str) -> bool:
        """判断是否为句子结尾"""
        sentence_endings = r'[.!?。！？]$'
        return bool(re.search(sentence_endings, text.strip()))
    
    def extract_simple(self, audio_path: str, language: str = "ja") -> List[Dict[str, Any]]:
        """
        简单字幕提取（使用默认设置）
        
        Args:
            audio_path: 音频文件路径
            language: 语言代码
        
        Returns:
            List[Dict]: 字幕列表
        """
        whisper_config = self.config.get('whisper', {})
        default_model = whisper_config.get('model', 'base')
        
        if not self.load_model(default_model):
            raise RuntimeError(f"无法加载默认模型: {default_model}")
        
        try:
            result = self.model.transcribe(audio_path, language=language)
            return self._process_whisper_result(result)
        except Exception as e:
            logger.exception(f"简单字幕提取失败: {e}")
            raise
    
    def get_available_models(self) -> List[str]:
        """获取可用的模型列表"""
        return list(whisper.available_models())
    
    def get_model_info(self, model_name: str) -> Dict[str, Any]:
        """获取模型信息"""
        model_sizes = {
            "tiny": {"params": "39M", "vram": "~1GB", "speed": "~32x"},
            "base": {"params": "74M", "vram": "~1GB", "speed": "~16x"},
            "small": {"params": "244M", "vram": "~2GB", "speed": "~6x"},
            "medium": {"params": "769M", "vram": "~5GB", "speed": "~2x"},
            "large": {"params": "1550M", "vram": "~10GB", "speed": "~1x"}
        }
        
        return model_sizes.get(model_name, {"params": "Unknown", "vram": "Unknown", "speed": "Unknown"})