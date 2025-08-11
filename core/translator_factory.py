import logging
from typing import Dict, Any, Optional
from .base_translator import BaseTranslator
from .ollama_translator import OllamaTranslator
from .enhanced_ollama_translator import EnhancedOllamaTranslator
from .openai_translator import OpenAITranslator
from .google_translator import GoogleTranslator

logger = logging.getLogger(__name__)

class TranslatorFactory:
    """翻译器工厂类"""
    
    _translators = {
        "ollama": OllamaTranslator,
        "enhanced_ollama": EnhancedOllamaTranslator,
        "openai": OpenAITranslator,
        "google": GoogleTranslator
    }
    
    @classmethod
    def create_translator(cls, translator_type: str, config: Dict[str, Any]) -> Optional[BaseTranslator]:
        """
        创建翻译器实例
        
        Args:
            translator_type: 翻译器类型 (ollama, openai, google)
            config: 翻译器配置
        
        Returns:
            BaseTranslator: 翻译器实例，如果创建失败返回None
        """
        if translator_type not in cls._translators:
            logger.error(f"不支持的翻译器类型: {translator_type}")
            return None
        
        try:
            translator_class = cls._translators[translator_type]
            translator_config = config.get(translator_type, {})
            return translator_class(translator_config)
        except Exception as e:
            logger.exception(f"创建翻译器失败 ({translator_type}): {e}")
            return None
    
    @classmethod
    def get_available_translators(cls) -> list:
        """获取可用的翻译器类型列表"""
        return list(cls._translators.keys())
    
    @classmethod
    def register_translator(cls, name: str, translator_class):
        """
        注册新的翻译器类型
        
        Args:
            name: 翻译器名称
            translator_class: 翻译器类
        """
        if not issubclass(translator_class, BaseTranslator):
            raise ValueError("翻译器类必须继承自BaseTranslator")
        
        cls._translators[name] = translator_class
    
    @classmethod
    def test_all_translators(cls, config: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """
        测试所有翻译器的可用性
        
        Args:
            config: 完整的翻译器配置
        
        Returns:
            Dict: 每个翻译器的测试结果
        """
        results = {}
        
        for translator_type in cls._translators:
            try:
                translator = cls.create_translator(translator_type, config)
                if translator:
                    if hasattr(translator, 'test_connection'):
                        results[translator_type] = translator.test_connection()
                    else:
                        results[translator_type] = {
                            "status": "success" if translator.is_available() else "error",
                            "message": "可用" if translator.is_available() else "不可用"
                        }
                else:
                    results[translator_type] = {
                        "status": "error",
                        "message": "创建翻译器失败"
                    }
            except Exception as e:
                results[translator_type] = {
                    "status": "error",
                    "message": f"测试失败: {e}"
                }
        
        return results

class TranslatorManager:
    """翻译器管理器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.translators = {}
        self.default_translator = config.get('default', 'ollama')
    
    def get_translator(self, translator_type: str = None) -> Optional[BaseTranslator]:
        """
        获取翻译器实例
        
        Args:
            translator_type: 翻译器类型，如果为None则使用默认翻译器
        
        Returns:
            BaseTranslator: 翻译器实例
        """
        if translator_type is None:
            translator_type = self.default_translator
        
        # 如果已经创建过，直接返回
        if translator_type in self.translators:
            return self.translators[translator_type]
        
        # 创建新的翻译器实例
        translator = TranslatorFactory.create_translator(translator_type, self.config)
        if translator:
            self.translators[translator_type] = translator
        
        return translator
    
    def set_default_translator(self, translator_type: str):
        """设置默认翻译器"""
        if translator_type in TranslatorFactory.get_available_translators():
            self.default_translator = translator_type
        else:
            raise ValueError(f"不支持的翻译器类型: {translator_type}")
    
    def get_available_translators(self) -> Dict[str, bool]:
        """获取所有翻译器的可用性状态"""
        status = {}
        
        for translator_type in TranslatorFactory.get_available_translators():
            translator = self.get_translator(translator_type)
            status[translator_type] = translator.is_available() if translator else False
        
        return status
    
    def translate_with_fallback(self, text: str, target_language: str = "zh",
                              source_language: str = "auto",
                              preferred_translator: str = None) -> str:
        """
        使用回退机制进行翻译
        
        Args:
            text: 要翻译的文本
            target_language: 目标语言
            source_language: 源语言
            preferred_translator: 首选翻译器
        
        Returns:
            str: 翻译结果
        """
        # 确定翻译器优先级
        translators_to_try = []
        
        if preferred_translator:
            translators_to_try.append(preferred_translator)
        
        # 添加默认翻译器
        if self.default_translator not in translators_to_try:
            translators_to_try.append(self.default_translator)
        
        # 添加其他可用翻译器
        for translator_type in TranslatorFactory.get_available_translators():
            if translator_type not in translators_to_try:
                translators_to_try.append(translator_type)
        
        # 依次尝试翻译
        for translator_type in translators_to_try:
            try:
                translator = self.get_translator(translator_type)
                if translator and translator.is_available():
                    result = translator.translate_text(text, target_language, source_language)
                    if result and result != text:  # 翻译成功且有变化
                        return result
            except Exception as e:
                logger.exception(f"翻译器 {translator_type} 失败: {e}")
                continue
        
        # 所有翻译器都失败，返回原文
        return text