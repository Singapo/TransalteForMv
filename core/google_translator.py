try:
    from googletrans import Translator as GoogleTranslatorAPI
    GOOGLETRANS_AVAILABLE = True
except ImportError:
    try:
        from googletrans_py import Translator as GoogleTranslatorAPI
        GOOGLETRANS_AVAILABLE = True
    except ImportError:
        GOOGLETRANS_AVAILABLE = False
        GoogleTranslatorAPI = None

from typing import List, Dict, Any
from .base_translator import BaseTranslator
import time
import logging

# 初始化模块级日志记录器
logger = logging.getLogger(__name__)

class GoogleTranslator(BaseTranslator):
    """Google翻译器"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        if not GOOGLETRANS_AVAILABLE:
            raise ImportError("googletrans package is not installed. Please install it with: pip install googletrans==4.0.0rc1")
        self.translator = GoogleTranslatorAPI()
        self.api_key = config.get('api_key', '')
        self.project_id = config.get('project_id', '')
        
        # 语言代码映射
        self.language_mapping = {
            "zh": "zh-cn",
            "ja": "ja",
            "en": "en",
            "ko": "ko",
            "fr": "fr",
            "de": "de",
            "es": "es",
            "ru": "ru"
        }
    
    def is_available(self) -> bool:
        """检查Google翻译服务是否可用"""
        if not GOOGLETRANS_AVAILABLE:
            return False
        try:
            # 测试简单翻译
            result = self.translator.translate("test", dest="zh-cn")
            return result is not None
        except Exception:
            return False
    
    def _map_language_code(self, language_code: str) -> str:
        """映射语言代码到Google翻译支持的格式"""
        return self.language_mapping.get(language_code, language_code)
    
    def translate_text(self, text: str, target_language: str = "zh", 
                      source_language: str = "auto") -> str:
        """翻译单个文本"""
        if not text.strip():
            return ""
        
        try:
            # 清理文本
            clean_text = self.clean_text(text)
            if not clean_text:
                return ""
            
            # 映射语言代码
            target_lang = self._map_language_code(target_language)
            source_lang = None if source_language == "auto" else self._map_language_code(source_language)
            
            # 执行翻译，添加更好的错误处理
            result = self.translator.translate(
                clean_text,
                dest=target_lang,
                src=source_lang
            )
            
            # 检查结果
            if result and hasattr(result, 'text') and result.text:
                translated_text = result.text.strip()
                # 确保翻译结果不为空且与原文不同
                if translated_text and translated_text != clean_text:
                    return translated_text
                else:
                    logger.warning(f"Google翻译结果无效: '{translated_text}'")
                    return clean_text
            else:
                logger.warning(f"Google翻译返回空结果")
                return clean_text
                
        except AttributeError as e:
            logger.exception(f"Google翻译属性错误: {e}")
            return text
        except Exception as e:
            logger.exception(f"Google翻译失败: {e}")
            return text
    
    def translate_batch(self, texts: List[str], target_language: str = "zh",
                       source_language: str = "auto", progress_callback=None) -> List[str]:
        """批量翻译文本"""
        if not texts:
            return []
        
        results = []
        total_count = len(texts)
        
        try:
            # 映射语言代码
            target_lang = self._map_language_code(target_language)
            source_lang = None if source_language == "auto" else self._map_language_code(source_language)
            
            # 清理文本
            clean_texts = [self.clean_text(text) for text in texts]
            
            if progress_callback:
                progress_callback(0, total_count, "开始批量翻译...")
            
            # 批量翻译
            translations = self.translator.translate(
                clean_texts,
                dest=target_lang,
                src=source_lang
            )
            
            if progress_callback:
                progress_callback(int(total_count * 0.7), total_count, "处理翻译结果...")
            
            # 处理结果
            for i, translation in enumerate(translations):
                if translation and hasattr(translation, 'text') and translation.text:
                    translated_text = translation.text.strip()
                    if translated_text:
                        results.append(translated_text)
                    else:
                        results.append(texts[i] if i < len(texts) else "")
                else:
                    results.append(texts[i] if i < len(texts) else "")
                
                if progress_callback:
                    progress_callback(i + 1, total_count, f"已处理 {i + 1}/{total_count}")
            
            # 添加延迟以避免频率限制
            if len(texts) > 5:
                time.sleep(1)
                
        except Exception as e:
            logger.exception(f"Google批量翻译失败，转为逐个翻译: {e}")
            
            # 逐个翻译
            for i, text in enumerate(texts):
                translated = self.translate_text(text, target_language, source_language)
                results.append(translated)
                
                if progress_callback:
                    progress_callback(i + 1, total_count, f"已处理 {i + 1}/{total_count}")
                
                # 添加小延迟
                time.sleep(0.1)
        
        if progress_callback:
            progress_callback(total_count, total_count, "翻译完成")
        
        return results
    
    def detect_language(self, text: str) -> str:
        """检测文本语言"""
        try:
            if not text or not text.strip():
                return "auto"
                
            result = self.translator.detect(text)
            if result and hasattr(result, 'lang') and result.lang:
                return result.lang
        except AttributeError as e:
            logger.exception(f"语言检测属性错误: {e}")
        except Exception as e:
            logger.exception(f"语言检测失败: {e}")
        
        return "auto"
    
    def get_supported_languages(self) -> Dict[str, str]:
        """获取支持的语言列表"""
        return {
            "auto": "自动检测",
            "zh": "中文",
            "en": "英语",
            "ja": "日语",
            "ko": "韩语",
            "fr": "法语",
            "de": "德语",
            "es": "西班牙语",
            "ru": "俄语",
            "it": "意大利语",
            "pt": "葡萄牙语",
            "ar": "阿拉伯语",
            "hi": "印地语",
            "th": "泰语",
            "vi": "越南语"
        }
    
    def test_connection(self) -> Dict[str, Any]:
        """测试连接"""
        try:
            # 测试简单翻译
            result = self.translator.translate("Hello", dest="zh-cn")
            
            if result and result.text:
                return {
                    "status": "success",
                    "message": "连接成功",
                    "test_translation": result.text,
                    "detected_language": result.src
                }
            else:
                return {
                    "status": "error",
                    "message": "翻译测试失败"
                }
                
        except Exception as e:
            return {
                "status": "error",
                "message": f"连接失败: {e}"
            }
    
    def translate_with_confidence(self, text: str, target_language: str = "zh",
                                source_language: str = "auto") -> Dict[str, Any]:
        """翻译并返回置信度信息"""
        try:
            clean_text = self.clean_text(text)
            if not clean_text:
                return {"text": "", "confidence": 0.0, "detected_language": "unknown"}
            
            target_lang = self._map_language_code(target_language)
            source_lang = None if source_language == "auto" else self._map_language_code(source_language)
            
            result = self.translator.translate(
                clean_text,
                dest=target_lang,
                src=source_lang
            )
            
            if result:
                return {
                    "text": result.text.strip() if result.text else clean_text,
                    "confidence": getattr(result, 'confidence', 0.8),  # Google翻译通常没有置信度
                    "detected_language": result.src if hasattr(result, 'src') else "unknown"
                }
            else:
                return {"text": clean_text, "confidence": 0.0, "detected_language": "unknown"}
                
        except Exception as e:
            logging.getLogger(__name__).exception(f"Google翻译失败: {e}")
            return {"text": text, "confidence": 0.0, "detected_language": "unknown"}