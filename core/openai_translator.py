import openai
from typing import List, Dict, Any
from .base_translator import BaseTranslator
import logging

# 初始化模块级日志记录器
logger = logging.getLogger(__name__)

class OpenAITranslator(BaseTranslator):
    """OpenAI翻译器"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api_key = config.get('api_key', '')
        self.model = config.get('model', 'gpt-3.5-turbo')
        self.base_url = config.get('base_url', 'https://api.openai.com/v1')
        
        # 配置OpenAI客户端
        if self.api_key:
            openai.api_key = self.api_key
            if self.base_url != 'https://api.openai.com/v1':
                openai.api_base = self.base_url
    
    def is_available(self) -> bool:
        """检查OpenAI服务是否可用"""
        if not self.api_key:
            return False
        
        try:
            # 尝试获取模型列表来测试连接
            client = openai.OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
            models = client.models.list()
            return True
        except Exception:
            return False
    
    def _create_translation_prompt(self, text: str, target_language: str, 
                                 source_language: str = "auto") -> str:
        """创建翻译提示词"""
        language_names = {
            "zh": "Chinese",
            "en": "English", 
            "ja": "Japanese",
            "ko": "Korean",
            "fr": "French",
            "de": "German",
            "es": "Spanish",
            "ru": "Russian"
        }
        
        target_lang_name = language_names.get(target_language, target_language)
        
        if source_language != "auto":
            source_lang_name = language_names.get(source_language, source_language)
            prompt = f"Translate the following {source_lang_name} text to {target_lang_name}. Only return the translation, no explanations:"
        else:
            prompt = f"Translate the following text to {target_lang_name}. Only return the translation, no explanations:"
        
        return prompt
    
    def translate_text(self, text: str, target_language: str = "zh", 
                      source_language: str = "auto") -> str:
        """翻译单个文本"""
        if not text.strip():
            return ""
        
        if not self.api_key:
            logger.error("OpenAI API密钥未配置")
            return text
        
        try:
            # 清理文本
            clean_text = self.clean_text(text)
            if not clean_text:
                return ""
            
            # 创建提示词
            system_prompt = self._create_translation_prompt(clean_text, target_language, source_language)
            
            # 调用OpenAI API
            client = openai.OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
            
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": clean_text}
                ],
                temperature=0.3,
                max_tokens=1000
            )
            
            if response.choices:
                translated_text = response.choices[0].message.content.strip()
                
                # 清理翻译结果
                if translated_text:
                    # 移除可能的引号
                    if translated_text.startswith('"') and translated_text.endswith('"'):
                        translated_text = translated_text[1:-1]
                    return translated_text
                else:
                    return clean_text
            else:
                return clean_text
                
        except Exception as e:
            logger.exception(f"OpenAI翻译失败: {e}")
            return text
    
    def translate_batch(self, texts: List[str], target_language: str = "zh",
                       source_language: str = "auto", progress_callback=None) -> List[str]:
        """批量翻译文本"""
        if not texts:
            return []
        
        if not self.api_key:
            logger.error("OpenAI API密钥未配置")
            return texts
        
        results = []
        total_count = len(texts)
        
        # 对于较短的文本，可以尝试批量处理
        if len(texts) <= 10 and all(len(text) < 100 for text in texts):
            try:
                if progress_callback:
                    progress_callback(0, total_count, "开始批量翻译...")
                
                # 合并文本进行批量翻译
                numbered_texts = [f"{i+1}. {text}" for i, text in enumerate(texts)]
                combined_text = "\n".join(numbered_texts)
                
                language_names = {
                    "zh": "Chinese",
                    "en": "English",
                    "ja": "Japanese", 
                    "ko": "Korean"
                }
                target_lang_name = language_names.get(target_language, target_language)
                
                system_prompt = f"Translate the following numbered texts to {target_lang_name}. Keep the numbering format and only return the translations:"
                
                client = openai.OpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url
                )
                
                response = client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": combined_text}
                    ],
                    temperature=0.3,
                    max_tokens=2000
                )
                
                if progress_callback:
                    progress_callback(int(total_count * 0.7), total_count, "处理翻译结果...")
                
                if response.choices:
                    translated_text = response.choices[0].message.content.strip()
                    
                    # 解析批量翻译结果
                    lines = translated_text.split('\n')
                    batch_results = []
                    
                    for line in lines:
                        line = line.strip()
                        if line and '. ' in line:
                            # 移除编号
                            translated = line.split('. ', 1)[1] if '. ' in line else line
                            batch_results.append(translated)
                    
                    # 如果批量翻译成功且结果数量匹配
                    if len(batch_results) == len(texts):
                        if progress_callback:
                            progress_callback(total_count, total_count, "批量翻译完成")
                        return batch_results
                        
            except Exception as e:
                logger.exception(f"批量翻译失败，转为逐个翻译: {e}")
                if progress_callback:
                    progress_callback(0, total_count, "批量翻译失败，转为逐个翻译")
        
        # 逐个翻译
        for i, text in enumerate(texts):
            if progress_callback:
                progress_callback(i, total_count, f"翻译文本 {i+1}/{total_count}")
            translated = self.translate_text(text, target_language, source_language)
            results.append(translated)
        
        if progress_callback:
            progress_callback(total_count, total_count, "翻译完成")
        
        return results
    
    def get_available_models(self) -> List[str]:
        """获取可用的模型列表"""
        if not self.api_key:
            return []
        
        try:
            client = openai.OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
            models = client.models.list()
            return [model.id for model in models.data if 'gpt' in model.id.lower()]
        except Exception as e:
            logger.exception(f"获取OpenAI模型列表失败: {e}")
            return []
    
    def test_connection(self) -> Dict[str, Any]:
        """测试连接"""
        if not self.api_key:
            return {
                "status": "error",
                "message": "API密钥未配置"
            }
        
        try:
            client = openai.OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
            
            # 测试简单的翻译请求
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Translate to Chinese:"},
                    {"role": "user", "content": "Hello"}
                ],
                max_tokens=10
            )
            
            if response.choices:
                return {
                    "status": "success",
                    "message": "连接成功",
                    "model": self.model,
                    "base_url": self.base_url
                }
            else:
                return {
                    "status": "error",
                    "message": "API响应异常"
                }
                
        except Exception as e:
            return {
                "status": "error",
                "message": f"连接失败: {e}"
            }