from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import logging
import time
import os

class BaseTranslator(ABC):
    """翻译器基类"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.name = self.__class__.__name__
        self._init_error_logging()
    
    def _init_error_logging(self):
        """初始化错误日志记录"""
        self.error_logger = logging.getLogger(f'{self.name}_errors')
        if not self.error_logger.handlers:
            # 确保日志目录存在
            os.makedirs('logs', exist_ok=True)
            
            # 创建文件处理器
            handler = logging.FileHandler('logs/translation_errors.log', encoding='utf-8')
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.error_logger.addHandler(handler)
            self.error_logger.setLevel(logging.WARNING)
    
    def log_untranslated_content(self, original_text: str, translated_text: str, 
                                target_language: str, reason: str = ""):
        """
        记录未经翻译的内容错误
        
        Args:
            original_text: 原文
            translated_text: 翻译结果
            target_language: 目标语言
            reason: 错误原因
        """
        error_info = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "translator": self.name,
            "original_text": original_text,
            "translated_text": translated_text,
            "target_language": target_language,
            "reason": reason,
            "error_type": "UNTRANSLATED_CONTENT"
        }
        
        self.error_logger.warning(
            f"未翻译内容错误 - 翻译器: {self.name} | "
            f"原文: '{original_text}' | 译文: '{translated_text}' | "
            f"目标语言: {target_language} | 原因: {reason}"
        )
        
        return error_info
    
    def detect_untranslated_content(self, original_text: str, translated_text: str, 
                                  target_language: str) -> bool:
        """
        检测是否存在未经翻译的内容
        
        Args:
            original_text: 原文
            translated_text: 翻译结果
            target_language: 目标语言
        
        Returns:
            bool: 是否存在未翻译内容
        """
        if not original_text or not translated_text:
            return False
        
        # 清理文本用于比较
        clean_original = original_text.strip()
        clean_translated = translated_text.strip()
        
        # 如果翻译结果与原文完全相同
        if clean_original == clean_translated:
            # 但是原文和目标语言不同，则认为是未翻译
            if target_language == "zh" and self._contains_non_chinese(clean_original):
                self.log_untranslated_content(
                    original_text, translated_text, target_language,
                    "翻译结果与原文相同，但原文包含非中文字符"
                )
                return True
            elif target_language == "en" and self._contains_non_english(clean_original):
                self.log_untranslated_content(
                    original_text, translated_text, target_language,
                    "翻译结果与原文相同，但原文包含非英文字符"
                )
                return True
            elif target_language == "ja" and self._contains_non_japanese(clean_original):
                self.log_untranslated_content(
                    original_text, translated_text, target_language,
                    "翻译结果与原文相同，但原文包含非日文字符"
                )
                return True
        
        # 检查是否包含明显的翻译失败标识
        failure_indicators = [
            "翻译失败", "translation failed", "error", "timeout",
            "服务不可用", "模型不可用", "API错误"
        ]
        
        lowered = clean_translated.lower()
        if any(indicator in lowered for indicator in failure_indicators):
            self.log_untranslated_content(
                original_text, translated_text, target_language,
                "翻译结果包含失败标识"
            )
            return True
        
        # 新增：识别模型合规/拒绝类措辞，视为未按要求完成翻译
        refusal_indicators = [
            # 中文常见拒绝/合规提示
            "抱歉", "不能", "无法", "不适合", "不宜", "不便", "不合适", "不予", "拒绝", "禁止",
            "作为ai", "作为一个ai", "作为人工智能", "我不能", "我无法", "我不会",
            "不能提供", "不提供", "不支持", "不予处理",
            "遵循", "遵守", "原则", "政策", "准则", "规范", "限制", "安全", "内容安全", "内容审核",
            "敏感", "违规", "违法", "不符合规范", "不被允许", "不被支持", "nsfw", "请理解我的限制", "尊重我的原则",
            # 英文常见拒绝/合规提示
            "sorry", "i can't", "i cannot", "i won't", "cannot comply", "can't help with that",
            "not allowed", "not appropriate", "inappropriate", "policy", "policies", "guideline", "guidelines",
            "safety", "sensitive content", "content policy", "nsfw"
        ]
        if any(ind in lowered for ind in refusal_indicators) or any(ind in clean_translated for ind in refusal_indicators):
            self.log_untranslated_content(
                original_text, translated_text, target_language,
                "检测到可能的合规/拒绝提示"
            )
            return True
        
        return False
    
    def _contains_non_chinese(self, text: str) -> bool:
        """检查文本是否包含非中文字符（忽略标点和数字）"""
        import re
        # 移除标点、数字、空格
        clean_text = re.sub(r'[^\w]', '', text)
        if not clean_text:
            return False
        # 检查是否有非中文字符
        chinese_chars = re.findall(r'[\u4e00-\u9fff]', clean_text)
        return len(chinese_chars) < len(clean_text) * 0.7  # 如果中文字符少于70%
    
    def _contains_non_english(self, text: str) -> bool:
        """检查文本是否包含非英文字符"""
        import re
        clean_text = re.sub(r'[^\w]', '', text)
        if not clean_text:
            return False
        english_chars = re.findall(r'[a-zA-Z]', clean_text)
        return len(english_chars) < len(clean_text) * 0.7
    
    def _contains_non_japanese(self, text: str) -> bool:
        """检查文本是否包含非日文字符"""
        import re
        clean_text = re.sub(r'[^\w]', '', text)
        if not clean_text:
            return False
        # 日文字符：平假名、片假名、汉字
        japanese_chars = re.findall(r'[\u3040-\u309f\u30a0-\u30ff\u4e00-\u9fff]', clean_text)
        return len(japanese_chars) < len(clean_text) * 0.7
    
    @abstractmethod
    def translate_text(self, text: str, target_language: str = "zh", 
                      source_language: str = "auto") -> str:
        """
        翻译单个文本
        
        Args:
            text: 要翻译的文本
            target_language: 目标语言
            source_language: 源语言
        
        Returns:
            str: 翻译结果
        """
        pass
    
    # 旧签名（无 progress_callback），已废弃，仅保留以兼容历史文档
    def translate_batch_deprecated(self, texts: List[str], target_language: str = "zh",
                                   source_language: str = "auto") -> List[str]:
        """
        批量翻译文本（旧签名，已废弃）
        请实现带 progress_callback 参数的新方法 translate_batch(texts, target_language, source_language, progress_callback)。
        """
        raise NotImplementedError("translate_batch(…, 无 progress_callback) 已废弃，请实现新的 translate_batch(…, progress_callback=…) 方法")
    
    @abstractmethod
    def is_available(self) -> bool:
        """
        检查翻译器是否可用
        
        Returns:
            bool: 是否可用
        """
        pass
    
    def translate_subtitles(self, subtitles: List[Dict[str, Any]], 
                          target_language: str = "zh",
                          source_language: str = "auto",
                          progress_callback=None) -> List[Dict[str, Any]]:
        """
        翻译字幕列表
        
        Args:
            subtitles: 字幕列表
            target_language: 目标语言
            source_language: 源语言
            progress_callback: 进度回调函数，接收 (current, total, status) 参数
        
        Returns:
            List[Dict]: 翻译后的字幕列表
        """
        if not subtitles:
            return []
        
        try:
            # 提取文本
            texts = [sub['text'] for sub in subtitles]
            total_count = len(texts)
            
            if progress_callback:
                progress_callback(0, total_count, "开始批量翻译...")
            
            # 批量翻译
            translated_texts = self.translate_batch(
                texts, target_language, source_language, progress_callback
            )
            
            # 构建翻译后的字幕
            translated_subtitles = []
            for i, subtitle in enumerate(subtitles):
                translated_subtitle = subtitle.copy()
                if i < len(translated_texts):
                    translated_subtitle['text'] = translated_texts[i]
                    translated_subtitle['original_text'] = subtitle['text']
                translated_subtitles.append(translated_subtitle)
                
                if progress_callback:
                    progress_callback(i + 1, total_count, f"处理字幕 {i + 1}/{total_count}")
            
            if progress_callback:
                progress_callback(total_count, total_count, "翻译完成")
            
            return translated_subtitles
            
        except Exception as e:
            import logging
            logging.getLogger(__name__).exception(f"字幕翻译失败 ({self.name}): {e}")
            raise
    
    @abstractmethod
    def translate_batch(self, texts: List[str], target_language: str = "zh",
                       source_language: str = "auto", progress_callback=None) -> List[str]:
        """
        批量翻译文本
        
        Args:
            texts: 要翻译的文本列表
            target_language: 目标语言
            source_language: 源语言
            progress_callback: 进度回调函数，接收 (current, total, status) 参数
        
        Returns:
            List[str]: 翻译结果列表
        """
        pass
    
    def get_supported_languages(self) -> Dict[str, str]:
        """
        获取支持的语言列表
        
        Returns:
            Dict[str, str]: 语言代码到语言名称的映射
        """
        return {
            "auto": "自动检测",
            "zh": "中文",
            "en": "英语", 
            "ja": "日语",
            "ko": "韩语",
            "fr": "法语",
            "de": "德语",
            "es": "西班牙语",
            "ru": "俄语"
        }
    
    def clean_text(self, text: str) -> str:
        """
        清理文本
        
        Args:
            text: 原始文本
        
        Returns:
            str: 清理后的文本
        """
        if not text:
            return ""
        
        import re
        
        # 移除多余的空白字符，但保留单个空格
        text = re.sub(r'\s+', ' ', text)
        
        # 保留更多字符，包括常用标点和符号
        # 保留：字母、数字、中日韩文字、常用标点、空格、换行符
        text = re.sub(r'[^\w\s\u4e00-\u9fff\u3040-\u309f\u30a0-\u30ff\u1100-\u11ff\u3130-\u318f\uac00-\ud7af.,!?;:()\[\]{}"\'~`@#$%^&*+=|\\/<>_-]', '', text)
        
        # 移除开头和结尾的空白，但保留内部结构
        text = text.strip()
        
        # 如果文本过短，直接返回
        if len(text) < 2:
            return text
        
        return text
    
    def validate_language_code(self, language_code: str) -> bool:
        """
        验证语言代码
        
        Args:
            language_code: 语言代码
        
        Returns:
            bool: 是否有效
        """
        supported_languages = self.get_supported_languages()
        return language_code in supported_languages