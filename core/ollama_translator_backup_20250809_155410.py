import requests
import json
from typing import List, Dict, Any
from .base_translator import BaseTranslator

class OllamaTranslator(BaseTranslator):
    """Ollama翻译器"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.base_url = config.get('base_url', 'http://localhost:11434')
        self.model = config.get('model', 'gemma3:12b')
        self.fast_model = config.get('fast_model', 'qwen3:8b')
        self.enable_fast_mode = config.get('enable_fast_mode', False)
        self.timeout = config.get('timeout', 30)
        self.max_tokens = config.get('max_tokens', 1000)
        self.custom_prompt = config.get('custom_prompt', 
            "请将以下文本翻译成{target_language}。要求：1.只返回翻译结果，不要添加任何解释、思考过程或其他内容 2.确保翻译成目标语言 3.保持原文的语气和风格\n\n原文：{text}")
        self.batch_prompt = config.get('batch_prompt',
            "请将以下编号的文本逐条翻译成{target_language}。要求：1.保持编号格式 2.只返回翻译结果，不要添加解释 3.确保每条都翻译成目标语言\n\n{text}")
        self.temperature = config.get('temperature', 0.1)
        self.top_p = config.get('top_p', 0.8)
    
    def is_available(self) -> bool:
        """检查Ollama服务是否可用"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception:
            return False
    
    def _get_model_for_task(self, text_length: int) -> str:
        """根据任务选择合适的模型"""
        if self.enable_fast_mode and text_length < 100:
            return self.fast_model
        return self.model
    
    def _clean_translation_result(self, text: str) -> str:
        """清理翻译结果，移除不需要的内容"""
        # 移除思考过程标签
        import re
        
        # 移除 <think>...</think> 标签及其内容
        text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
        
        # 移除中文思考过程
        text = re.sub(r'思考[：:].+?(?=\n|$)', '', text, flags=re.MULTILINE)
        text = re.sub(r'分析[：:].+?(?=\n|$)', '', text, flags=re.MULTILINE)
        
        # 移除引号
        text = text.strip()
        if text.startswith('"') and text.endswith('"'):
            text = text[1:-1]
        if text.startswith("'") and text.endswith("'"):
            text = text[1:-1]
        
        # 移除多余的换行和空格
        text = re.sub(r'\n+', '\n', text)
        text = text.strip()
        
        return text
    
    def _is_valid_translation(self, translated: str, original: str, target_language: str) -> bool:
        """验证翻译质量"""
        if not translated:
            return False
        
        # 如果翻译结果与原文完全相同，只有在原文很短时才认为无效
        if translated == original and len(original) > 10:
            return False
        
        # 放宽长度检查（翻译结果不应该过短或过长）
        if len(translated) < len(original) * 0.2 or len(translated) > len(original) * 5:
            return False
        
        # 检查是否包含目标语言的字符（放宽要求）
        import re
        if target_language == "zh":
            # 中文应该包含中文字符，但降低比例要求
            chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', translated))
            if chinese_chars < len(translated) * 0.1 and len(translated) > 5:
                return False
        elif target_language == "ja":
            # 日文应该包含日文字符，但对短文本放宽
            if len(translated) > 10 and not re.search(r'[\u3040-\u309f\u30a0-\u30ff\u4e00-\u9fff]', translated):
                return False
        elif target_language == "en":
            # 英文应该主要是拉丁字符，但降低比例要求
            english_chars = len(re.findall(r'[a-zA-Z]', translated))
            if english_chars < len(translated) * 0.3 and len(translated) > 5:
                return False
        
        # 检查是否包含明显的错误标记（减少误判）
        error_patterns = [
            r'翻译[：:]\s*$',  # 只匹配行尾的翻译标记
            r'原文[：:]\s*$',  # 只匹配行尾的原文标记
            r'结果[：:]\s*$',  # 只匹配行尾的结果标记
            r'Translation[：:]\s*$',
            r'Original[：:]\s*$',
            r'<[^>]{20,}>',  # 只匹配很长的HTML标签
        ]
        
        for pattern in error_patterns:
            if re.search(pattern, translated):
                return False
        
        return True
    
    def _create_translation_prompt(self, text: str, target_language: str, 
                                 source_language: str = "auto") -> str:
        """创建翻译提示词"""
        language_names = {
            "zh": "中文",
            "en": "英语",
            "ja": "日语", 
            "ko": "韩语",
            "fr": "法语",
            "de": "德语",
            "es": "西班牙语",
            "ru": "俄语"
        }
        
        target_lang_name = language_names.get(target_language, target_language)
        
        # 使用自定义提示词模板
        prompt = self.custom_prompt.format(
            target_language=target_lang_name,
            text=text
        )
        
        return prompt
    
    def translate_text(self, text: str, target_language: str = "zh", 
                      source_language: str = "auto") -> str:
        """翻译单个文本"""
        if not text.strip():
            return ""
        
        # 清理文本
        clean_text = self.clean_text(text)
        if not clean_text:
            return ""
        
        # 最多重试3次
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # 选择模型
                model = self._get_model_for_task(len(clean_text))
                
                # 创建提示词
                prompt = self._create_translation_prompt(clean_text, target_language, source_language)
                
                # 根据重试次数调整参数
                temperature = self.temperature + (attempt * 0.1)  # 重试时增加随机性
                
                # 调用Ollama API
                response = requests.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": min(temperature, 0.7),
                            "top_p": self.top_p,
                            "max_tokens": self.max_tokens,
                            "stop": ["<think>", "</think>", "思考：", "分析：", "翻译：", "原文："]
                        }
                    },
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    result = response.json()
                    translated_text = result.get('response', '').strip()
                    
                    # 清理翻译结果
                    if translated_text:
                        translated_text = self._clean_translation_result(translated_text)
                        
                        # 验证翻译质量
                        if self._is_valid_translation(translated_text, clean_text, target_language):
                            return translated_text
                        else:
                            if attempt < max_retries - 1:
                                print(f"翻译质量不佳，第{attempt + 1}次重试: {translated_text[:50]}...")
                                continue
                            else:
                                print(f"重试{max_retries}次后仍质量不佳，返回最后结果: {translated_text[:50]}...")
                                return translated_text
                    else:
                        if attempt < max_retries - 1:
                            print(f"翻译结果为空，第{attempt + 1}次重试")
                            continue
                        else:
                            return clean_text
                else:
                    print(f"Ollama API错误 (尝试{attempt + 1}): {response.status_code}")
                    if attempt < max_retries - 1:
                        continue
                    else:
                        return clean_text
                        
            except requests.exceptions.Timeout:
                print(f"Ollama翻译超时 (尝试{attempt + 1}/{max_retries})")
                print(f"当前超时设置: {self.timeout}秒")
                if attempt == 0:  # 第一次超时时给出优化建议
                    print("💡 性能优化建议:")
                    print("   1. 检查Ollama是否启用GPU加速")
                    print("   2. 考虑使用更小的模型")
                    print("   3. 启用快速模式处理短文本")
                if attempt < max_retries - 1:
                    continue
                else:
                    print("⚠️  所有重试均超时，建议检查GPU加速设置")
                    return text
            except Exception as e:
                print(f"Ollama翻译失败 (尝试{attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    continue
                else:
                    return text
        
        return text
    
    def translate_batch(self, texts: List[str], target_language: str = "zh",
                       source_language: str = "auto") -> List[str]:
        """批量翻译文本"""
        if not texts:
            return []
        
        results = []
        
        # 对于较短的文本，可以尝试批量处理
        if len(texts) <= 5 and all(len(text) < 50 for text in texts):
            try:
                # 合并文本进行批量翻译
                combined_text = "\n".join(f"{i+1}. {text}" for i, text in enumerate(texts))
                
                language_names = {
                    "zh": "中文",
                    "en": "英语", 
                    "ja": "日语",
                    "ko": "韩语"
                }
                target_lang_name = language_names.get(target_language, target_language)
                
                # 使用自定义批量提示词模板
                prompt = self.batch_prompt.format(
                    target_language=target_lang_name,
                    text=combined_text
                )
                
                model = self._get_model_for_task(len(combined_text))
                
                response = requests.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": self.temperature,
                            "top_p": self.top_p,
                            "max_tokens": self.max_tokens * len(texts),
                            "stop": ["<think>", "</think>", "思考：", "分析："]
                        }
                    },
                    timeout=self.timeout * 2  # 批量翻译给更多时间
                )
                
                if response.status_code == 200:
                    result = response.json()
                    batch_result = result.get('response', '').strip()
                    
                    # 清理批量翻译结果
                    batch_result = self._clean_translation_result(batch_result)
                    
                    # 解析批量翻译结果
                    lines = batch_result.split('\n')
                    batch_results = []
                    
                    for i, text in enumerate(texts):
                        # 查找对应编号的翻译
                        target_line = f"{i+1}."
                        found = False
                        for line in lines:
                            if line.strip().startswith(target_line):
                                translated = line.replace(target_line, '').strip()
                                # 验证翻译质量
                                if self._is_valid_translation(translated, text, target_language):
                                    batch_results.append(translated)
                                else:
                                    # 质量不佳，使用单独翻译
                                    batch_results.append(self.translate_text(text, target_language, source_language))
                                found = True
                                break
                        
                        if not found:
                            # 如果没找到对应翻译，使用单独翻译
                            batch_results.append(self.translate_text(text, target_language, source_language))
                    
                    # 如果批量翻译成功且结果数量匹配
                    if len(batch_results) == len(texts):
                        return batch_results
                        
            except Exception as e:
                print(f"批量翻译失败，转为逐个翻译: {e}")
        
        # 逐个翻译
        for text in texts:
            translated = self.translate_text(text, target_language, source_language)
            results.append(translated)
        
        return results
    
    def get_available_models(self) -> List[str]:
        """获取可用的模型列表"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return [model['name'] for model in data.get('models', [])]
        except Exception as e:
            print(f"获取Ollama模型列表失败: {e}")
        
        return []
    
    def check_gpu_acceleration(self) -> Dict[str, Any]:
        """检查GPU加速状态"""
        try:
            # 检查正在运行的模型
            response = requests.get(f"{self.base_url}/api/ps", timeout=5)
            if response.status_code == 200:
                data = response.json()
                models = data.get('models', [])
                
                gpu_info = {
                    "gpu_detected": False,
                    "running_models": [],
                    "recommendations": []
                }
                
                for model in models:
                    model_info = {
                        "name": model.get('name', ''),
                        "size": model.get('size', 0),
                        "digest": model.get('digest', '')
                    }
                    gpu_info["running_models"].append(model_info)
                
                # 简单的GPU检测建议
                if not models:
                    gpu_info["recommendations"].append("没有运行中的模型，建议预加载模型以提高响应速度")
                
                gpu_info["recommendations"].extend([
                    "确保Ollama使用GPU: 重启Ollama服务",
                    "检查NVIDIA驱动和CUDA是否正确安装",
                    "考虑使用更小的模型如qwen3:8b提高速度"
                ])
                
                return gpu_info
                
        except Exception as e:
            return {
                "gpu_detected": False,
                "error": str(e),
                "recommendations": [
                    "无法检测GPU状态，请手动检查Ollama配置",
                    "确保Ollama服务正在运行"
                ]
            }

    def test_connection(self) -> Dict[str, Any]:
        """测试连接"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = self.get_available_models()
                gpu_info = self.check_gpu_acceleration()
                
                return {
                    "status": "success",
                    "message": "连接成功",
                    "models": models,
                    "current_model": self.model,
                    "fast_model": self.fast_model,
                    "gpu_info": gpu_info
                }
            else:
                return {
                    "status": "error",
                    "message": f"HTTP错误: {response.status_code}"
                }
        except Exception as e:
            return {
                "status": "error", 
                "message": f"连接失败: {e}"
            }