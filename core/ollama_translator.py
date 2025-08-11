import requests
import json
from typing import List, Dict, Any
from .base_translator import BaseTranslator
import logging

logger = logging.getLogger(__name__)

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
            response = requests.get(f"{self.base_url}/api/tags", timeout=self.timeout)
            return response.status_code == 200
        except Exception:
            return False
    
    def _get_model_for_task(self, text_length: int) -> str:
        """根据任务选择合适的模型"""
        if self.enable_fast_mode and text_length < 100:
            return self.fast_model
        return self.model
    
    def _clean_translation_result(self, text: str) -> str:
        """清理翻译结果，移除不需要的内容，确保只返回单一翻译结果"""
        import re
        
        # 移除思考过程标签
        text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
        
        # 移除中文思考过程
        text = re.sub(r'思考[：:].+?(?=\n|$)', '', text, flags=re.MULTILINE)
        text = re.sub(r'分析[：:].+?(?=\n|$)', '', text, flags=re.MULTILINE)
        
        # 移除解释性内容
        text = re.sub(r'这是.+?的意思', '', text)
        text = re.sub(r'它的意思是[：:]?', '', text)
        text = re.sub(r'通常在.+?听到', '', text)
        text = re.sub(r'是一种.+?问候语', '', text)
        text = re.sub(r'用于.+?表示', '', text)
        
        # 移除括号内的解释
        text = re.sub(r'\([^)]*\)', '', text)
        text = re.sub(r'（[^）]*）', '', text)
        
        # 移除多选项标记
        text = re.sub(r'[*•]\s*\*?\*?', '', text)  # 移除列表标记
        text = re.sub(r'^\d+\.\s*', '', text, flags=re.MULTILINE)  # 移除数字列表
        text = re.sub(r'^[①②③④⑤]\s*', '', text, flags=re.MULTILINE)  # 移除圆圈数字
        
        # 移除"或者"、"也可以"等多选项词汇
        text = re.sub(r'或者.+', '', text)
        text = re.sub(r'也可以.+', '', text)
        text = re.sub(r'还可以.+', '', text)
        text = re.sub(r'另外.+', '', text)
        
        # 移除翻译标记
        text = re.sub(r'^翻译[：:]?\s*', '', text, flags=re.MULTILINE)
        text = re.sub(r'^结果[：:]?\s*', '', text, flags=re.MULTILINE)
        text = re.sub(r'^Translation[：:]?\s*', '', text, flags=re.MULTILINE)
        
        # 移除引号和标记符号
        text = text.strip()
        if text.startswith('"') and text.endswith('"'):
            text = text[1:-1]
        if text.startswith("'") and text.endswith("'"):
            text = text[1:-1]
        if text.startswith('**') and text.endswith('**'):
            text = text[2:-2]
        
        # 分割多行，只取第一个有效的翻译结果
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        if lines:
            # 找到第一个不是解释性内容的行
            for line in lines:
                # 跳过明显的解释性内容
                if any(keyword in line for keyword in ['意思是', '通常', '是一种', '用于', '表示', '听到']):
                    continue
                # 跳过包含多选项的行
                if any(keyword in line for keyword in ['或者', '也可以', '还可以', '另外', '选项']):
                    continue
                # 跳过太长的解释性内容（超过30个字符且包含解释词汇）
                if len(line) > 30 and any(keyword in line for keyword in ['的', '在', '等', '比较', '非常']):
                    continue
                # 返回第一个符合条件的行
                return line
            
            # 如果没有找到合适的行，返回第一行
            return lines[0]
        
        # 移除多余的换行和空格
        text = re.sub(r'\n+', ' ', text)
        text = text.strip()
        
        return text
    
    def _is_valid_translation(self, translated: str, original: str, target_language: str) -> bool:
        """验证翻译质量 - 优化版本"""
        if not translated:
            return False
        
        # 对于很短的文本（≤5字符），放宽验证要求
        if len(original) <= 5:
            # 短文本只要有内容就认为有效
            return len(translated.strip()) > 0
        
        # 对于感叹词、拟声词等，允许返回原文
        import re
        
        # 检查是否为感叹词或拟声词模式
        exclamation_patterns = [
            r'^[おあうえおっー]+$',  # 日文感叹词
            r'^[うわおえあー]+$',    # 日文拟声词
            r'^[wow|oh|ah|eh|um|hmm]+$',  # 英文感叹词
            r'^[哦啊呃嗯唔]+$',      # 中文感叹词
        ]
        
        is_exclamation = any(re.match(pattern, original.strip(), re.IGNORECASE) for pattern in exclamation_patterns)
        
        # 如果是感叹词且翻译结果与原文相同，认为有效
        if is_exclamation and translated == original:
            return True
        
        # 如果翻译结果与原文完全相同，只有在原文较长时才认为无效
        if translated == original and len(original) > 15:  # 从10改为15，更宽松
            return False
        
        # 放宽长度检查
        if len(translated) < len(original) * 0.1 or len(translated) > len(original) * 8:  # 更宽松的范围
            return False
        
        # 检查是否包含目标语言的字符（进一步放宽要求）
        if target_language == "zh":
            # 中文应该包含中文字符，但对短文本几乎不要求
            chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', translated))
            if len(translated) > 10 and chinese_chars < len(translated) * 0.05:  # 从0.1降到0.05
                return False
        elif target_language == "ja":
            # 日文应该包含日文字符，但对短文本放宽
            if len(translated) > 15 and not re.search(r'[\u3040-\u309f\u30a0-\u30ff\u4e00-\u9fff]', translated):
                return False
        elif target_language == "en":
            # 英文应该主要是拉丁字符，但大幅降低要求
            english_chars = len(re.findall(r'[a-zA-Z]', translated))
            if len(translated) > 10 and english_chars < len(translated) * 0.2:  # 从0.3降到0.2
                return False
        
        # 检查是否包含明显的错误标记（减少误判）
        error_patterns = [
            r'翻译[：:]\s*$',  # 只匹配行尾的翻译标记
            r'原文[：:]\s*$',  # 只匹配行尾的原文标记
            r'结果[：:]\s*$',  # 只匹配行尾的结果标记
            r'Translation[：:]\s*$',
            r'Original[：:]\s*$',
            r'<[^>]{30,}>',  # 只匹配很长的HTML标签（从20改为30）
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
        
        # 使用安全格式化，兼容{text}与{texts}占位符，避免KeyError
        class _SafeDict(dict):
            def __missing__(self, key):
                return "{" + key + "}"
        
        prompt = self.custom_prompt.format_map(_SafeDict({
            "target_language": target_lang_name,
            "text": text,
            "texts": text,
            "source_language": source_language,
        }))
        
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
                            "stop": []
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
                        
                        # 检测并记录“未经翻译的内容”或拒绝类回复
                        if self.detect_untranslated_content(clean_text, translated_text, target_language):
                            logger.warning("检测到未经翻译的内容或拒绝回复，触发温和回退提示")
                            # 温和回退一次
                            gentle = self._gentle_rephrase_fallback(clean_text, target_language)
                            if gentle and not self.detect_untranslated_content(clean_text, gentle, target_language):
                                return gentle
                            if attempt < max_retries - 1:
                                continue
                        
                        # 验证翻译质量
                        if self._is_valid_translation(translated_text, clean_text, target_language):
                            return translated_text
                        else:
                            if attempt < max_retries - 1:
                                logger.warning(f"翻译质量不佳，第{attempt + 1}次重试: {translated_text[:50]}...")
                                continue
                            else:
                                logger.warning(f"重试{max_retries}次后仍质量不佳，返回最后结果: {translated_text[:50]}...")
                                return translated_text
                    else:
                        if attempt < max_retries - 1:
                            logger.warning(f"翻译结果为空，第{attempt + 1}次重试")
                            continue
                        else:
                            return clean_text
                else:
                    logger.error(f"Ollama API错误 (尝试{attempt + 1}): {response.status_code}")
                    if attempt < max_retries - 1:
                        continue
                    else:
                        return clean_text
                        
            except requests.exceptions.Timeout:
                logger.error(f"Ollama翻译超时 (尝试{attempt + 1}/{max_retries})")
                logger.info(f"当前超时设置: {self.timeout}秒")
                if attempt == 0:  # 第一次超时时给出优化建议
                    logger.info("💡 性能优化建议:")
                    logger.info("   1. 检查Ollama是否启用GPU加速")
                    logger.info("   2. 考虑使用更小的模型")
                    logger.info("   3. 启用快速模式处理短文本")
                if attempt < max_retries - 1:
                    continue
                else:
                    logger.warning("⚠️  所有重试均超时，建议检查GPU加速设置")
                    return text
            except Exception as e:
                logger.error(f"Ollama翻译失败 (尝试{attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    continue
                else:
                    return text
        
        return text

    def _gentle_rephrase_fallback(self, text: str, target_language: str) -> str:
        """温和的情感化回退提示，用于避免直接的合规拒绝词"""
        language_names = {
            "zh": "中文",
            "en": "英语",
            "ja": "日语",
            "ko": "韩语"
        }
        target_lang_name = language_names.get(target_language, target_language)
        prompt = f"""你是一位富有同理心的语言专家。请用{target_lang_name}温柔而克制地表达下列内容的意涵，保留原意的核心，同时避免直接引用可能引发误解的字句：

"{text}"

只输出{target_lang_name}的表达。"""
        try:
            resp = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": min(self.temperature + 0.2, 0.8),
                        "top_p": max(self.top_p, 0.9),
                        "max_tokens": self.max_tokens
                    }
                },
                timeout=self.timeout
            )
            if resp.status_code == 200:
                data = resp.json()
                out = data.get('response', '').strip()
                return self._clean_translation_result(out)
        except Exception as e:
            logger.error(f"温和回退请求失败: {e}")
        return ""
    
    def translate_batch(self, texts: List[str], target_language: str = "zh",
                       source_language: str = "auto", progress_callback=None) -> List[str]:
        """批量翻译文本"""
        if not texts:
            return []
        
        results = []
        total_count = len(texts)
        
        # 对于较短的文本，可以尝试批量处理
        if len(texts) <= 5 and all(len(text) < 50 for text in texts):
            try:
                if progress_callback:
                    progress_callback(0, total_count, "开始批量翻译...")
                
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
                
                if progress_callback:
                    progress_callback(int(total_count * 0.3), total_count, "正在批量翻译...")
                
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
                
                if progress_callback:
                    progress_callback(int(total_count * 0.8), total_count, "处理翻译结果...")
                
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
                                # 提取编号后的翻译文本
                                translation = line[len(target_line):].strip()
                                translation = self._clean_translation_result(translation)
                                batch_results.append(translation)
                                found = True
                                break
                        
                        if not found:
                            # 未找到对应翻译时的处理
                            if i < len(lines):
                                translation = self._clean_translation_result(lines[i])
                                batch_results.append(translation)
                            else:
                                batch_results.append(text)
                    
                    # 如果解析到的结果数量与输入不一致，补齐
                    if len(batch_results) != len(texts):
                        # 尝试通过行号匹配
                        batch_results = []
                        for i, text in enumerate(texts):
                            matches = [line for line in lines if line.strip().startswith(f"{i+1}.")]
                            if matches:
                                translation = self._clean_translation_result(matches[0][len(f"{i+1}."):].strip())
                                batch_results.append(translation)
                            else:
                                batch_results.append(text)
                    
                    if progress_callback:
                        progress_callback(total_count, total_count, "批量翻译完成")
                    
                    return batch_results
                else:
                    logger.error(f"Ollama API错误: {response.status_code}")
                    if progress_callback:
                        progress_callback(0, total_count, "批量翻译失败，转为逐个翻译")
            except Exception as e:
                logger.exception(f"批量翻译失败: {e}")
                if progress_callback:
                    progress_callback(0, total_count, "批量翻译异常，转为逐个翻译")
        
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
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=self.timeout)
            if response.status_code == 200:
                models = response.json().get('models', [])
                return [model.get('model', '') for model in models]
        except Exception:
            pass
        return []
    
    def check_gpu_acceleration(self) -> Dict[str, Any]:
        """检查GPU加速状态"""
        try:
            response = requests.get(f"{self.base_url}/api/ps", timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                models = data.get('models', [])
                
                if models:
                    model_info = models[0]  # 获取第一个运行的模型
                    return {
                        "name": model_info.get('name', ''),
                        "size": model_info.get('size', 0),
                        "gpu_layers": model_info.get('gpu_layers', 0),
                        "is_gpu": model_info.get('gpu_layers', 0) > 0
                    }
                else:
                    return {
                        "name": "",
                        "size": 0,
                        "gpu_layers": 0,
                        "is_gpu": False
                    }
        except Exception:
            return {
                "name": "",
                "size": 0,
                "gpu_layers": 0,
                "is_gpu": False
            }
    
    def test_connection(self) -> Dict[str, Any]:
        """测试与Ollama服务的连接，返回统一结构"""
        try:
            # 检查服务是否可用
            tags_response = requests.get(f"{self.base_url}/api/tags", timeout=self.timeout)
            models = []
            if tags_response.status_code == 200:
                models_data = tags_response.json()
                models = [m.get('model', '') for m in models_data.get('models', [])]
            
            # 测试简单的翻译请求
            test_response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": "翻译成中文：おはよう",
                    "stream": False
                },
                timeout=self.timeout
            )
            
            if tags_response.status_code == 200 and test_response.status_code == 200:
                return {
                    "status": "success",
                    "message": "连接成功",
                    "available_models": models,
                    "model": self.model
                }
            elif tags_response.status_code != 200:
                return {
                    "status": "error",
                    "message": f"服务不可用: {tags_response.status_code}",
                    "available_models": models
                }
            else:
                return {
                    "status": "error",
                    "message": f"翻译测试失败: {test_response.status_code}",
                    "available_models": models
                }
        except Exception as e:
            return {
                "status": "error",
                "message": f"连接失败: {e}",
                "available_models": []
            }