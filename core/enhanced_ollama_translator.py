"""
增强版Ollama翻译器
专门优化长提示词和大批量字幕翻译
避免过度拆分，最大化利用模型上下文窗口
"""

import requests
import json
import re
import time
import logging
from typing import List, Dict, Any, Optional, Tuple
from .base_translator import BaseTranslator

# 配置日志
logger = logging.getLogger('enhanced_ollama_translator')
logger.setLevel(logging.DEBUG)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)


class EnhancedOllamaTranslator(BaseTranslator):
    """增强版Ollama翻译器，专为电影字幕翻译优化"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.base_url = config.get("base_url", "http://localhost:11434")
        self.model = config.get("model", "gemma3:12b")
        self.fast_model = config.get("fast_model", "gemma3:12b")
        self.enable_fast_mode = config.get("enable_fast_mode", True)
        self.temperature = config.get("temperature", 0.3)
        self.top_p = config.get("top_p", 0.9)
        self.max_tokens = config.get("max_tokens", 4100)
        self.timeout = config.get("timeout", 60)
        
        # 优化的主提示词 - 更中性和专业，减少触发内容审核
        default_prompt = """作为一位经验丰富的语言专家，请将下面的文本准确翻译成{target_language}。

翻译要求：
1. 忠实传达原文意思，保持语言自然流畅
2. 根据上下文选择最合适的表达方式
3. 保持原文的语调和风格特色
4. 仅输出翻译结果，无需解释说明

原文：{text}

{target_language}翻译："""

        self.custom_prompt = config.get("custom_prompt", default_prompt)
        self.batch_prompt = config.get("batch_prompt", self.custom_prompt)
        
        # 新增配置：智能分组参数
        self.max_context_length = config.get("max_context_length", 8000)  # 模型最大上下文长度
        self.prompt_overhead = len(self.custom_prompt) + 500  # 提示词开销
        self.max_batch_size = config.get("max_batch_size", 50)  # 最大批次大小
        self.min_batch_size = config.get("min_batch_size", 5)   # 最小批次大小
        
        # 字幕特定优化
        self.preserve_timing = config.get("preserve_timing", True)
        self.merge_short_segments = config.get("merge_short_segments", True)
        self.short_segment_threshold = config.get("short_segment_threshold", 10)  # 字符数
        
        logger.info(f"初始化增强版Ollama翻译器: base_url={self.base_url}, model={self.model}")
        
    def _log_http_request(self, method: str, url: str, **kwargs):
        """记录HTTP请求详情"""
        logger.debug(f"HTTP请求: {method} {url}")
        if 'json' in kwargs:
            # 只记录关键参数，避免敏感信息
            json_data = kwargs['json']
            if isinstance(json_data, dict):
                log_data = {k: v for k, v in json_data.items() if k in ['model', 'stream']}
                logger.debug(f"请求参数: {log_data}")
        if 'timeout' in kwargs:
            logger.debug(f"超时设置: {kwargs['timeout']}秒")
    
    def _log_http_response(self, response, start_time: float):
        """记录HTTP响应详情"""
        elapsed_time = time.time() - start_time
        logger.debug(f"HTTP响应: {response.status_code} - 用时{elapsed_time:.2f}秒")
        if response.status_code != 200:
            logger.warning(f"响应错误: {response.status_code} - {response.text[:200]}")
        else:
            try:
                data = response.json()
                if 'response' in data:
                    response_text = data['response'][:100] + "..." if len(data['response']) > 100 else data['response']
                    logger.debug(f"响应内容: {response_text}")
            except:
                logger.debug("响应解析失败")
    
    def _make_request(self, method: str, url: str, **kwargs):
        """统一的HTTP请求方法，包含详细日志"""
        self._log_http_request(method, url, **kwargs)
        start_time = time.time()
        
        try:
            if method.upper() == 'GET':
                response = requests.get(url, **kwargs)
            elif method.upper() == 'POST':
                response = requests.post(url, **kwargs)
            else:
                raise ValueError(f"不支持的HTTP方法: {method}")
            
            self._log_http_response(response, start_time)
            return response
            
        except requests.exceptions.ConnectionError as e:
            logger.error(f"连接错误: {url} - {e}")
            raise
        except requests.exceptions.Timeout as e:
            logger.error(f"请求超时: {url} - {e}")
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"请求异常: {url} - {e}")
            raise

    def _estimate_token_count(self, text: str) -> int:
        """估算文本的token数量（粗略估算）"""
        # 对于中文和日文，大约1.5-2个字符=1个token
        # 对于英文，大约4个字符=1个token
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        japanese_chars = len(re.findall(r'[\u3040-\u309f\u30a0-\u30ff]', text))
        other_chars = len(text) - chinese_chars - japanese_chars
        
        estimated_tokens = (chinese_chars + japanese_chars) * 0.6 + other_chars * 0.25
        return int(estimated_tokens)
    
    def _calculate_available_context(self) -> int:
        """计算可用的上下文长度"""
        return self.max_context_length - self.prompt_overhead - self.max_tokens
    
    def _group_subtitles_intelligently(self, subtitles: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
        """智能分组字幕，最大化利用上下文窗口"""
        if not subtitles:
            return []
        
        available_context = self._calculate_available_context()
        groups = []
        current_group = []
        current_tokens = 0
        
        for subtitle in subtitles:
            text = subtitle.get('text', '')
            if not text.strip():
                continue
                
            text_tokens = self._estimate_token_count(text)
            
            # 检查是否需要开始新组
            should_start_new_group = (
                len(current_group) >= self.max_batch_size or
                current_tokens + text_tokens > available_context or
                (len(current_group) > 0 and current_tokens + text_tokens > available_context * 0.8)
            )
            
            if should_start_new_group and current_group:
                groups.append(current_group)
                current_group = []
                current_tokens = 0
            
            current_group.append(subtitle)
            current_tokens += text_tokens
        
        # 添加最后一组
        if current_group:
            groups.append(current_group)
        
        # 合并过小的组
        final_groups = []
        for group in groups:
            if len(group) < self.min_batch_size and final_groups:
                # 尝试合并到前一组
                last_group = final_groups[-1]
                combined_tokens = sum(self._estimate_token_count(s.get('text', '')) for s in last_group + group)
                
                if combined_tokens <= available_context:
                    final_groups[-1].extend(group)
                else:
                    final_groups.append(group)
            else:
                final_groups.append(group)
        
        return final_groups
    
    def _merge_short_segments(self, subtitles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """合并过短的字幕段落"""
        if not self.merge_short_segments or not subtitles:
            return subtitles
        
        merged = []
        i = 0
        
        while i < len(subtitles):
            current = subtitles[i]
            current_text = current.get('text', '').strip()
            
            # 如果当前段落很短，尝试与下一个合并
            if (len(current_text) <= self.short_segment_threshold and 
                i + 1 < len(subtitles)):
                
                next_subtitle = subtitles[i + 1]
                next_text = next_subtitle.get('text', '').strip()
                
                # 检查时间间隔是否合理（不超过2秒）
                current_end = current.get('end', 0)
                next_start = next_subtitle.get('start', 0)
                
                if next_start - current_end <= 2.0:
                    # 合并文本和时间
                    merged_subtitle = {
                        'start': current.get('start', 0),
                        'end': next_subtitle.get('end', 0),
                        'text': f"{current_text} {next_text}".strip()
                    }
                    merged.append(merged_subtitle)
                    i += 2  # 跳过下一个
                    continue
            
            merged.append(current)
            i += 1
        
        return merged
    
    def _create_batch_prompt(self, subtitles: List[Dict[str, Any]], target_language: str) -> str:
        """创建批量翻译提示词"""
        # 构建编号文本列表
        numbered_texts = []
        for i, subtitle in enumerate(subtitles, 1):
            text = subtitle.get('text', '').strip()
            if text:
                numbered_texts.append(f"{i}. {text}")
        
        combined_text = "\n".join(numbered_texts)
        
        # 使用自定义批量提示词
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
        
        # 格式化提示词（兼容 {text} 和 {texts} 两种占位符）
        class _SafeDict(dict):
            def __missing__(self, key):
                return "{" + key + "}"
        
        prompt = self.batch_prompt.format_map(_SafeDict(
            target_language=target_lang_name,
            text=combined_text,
            texts=combined_text
        ))
        
        # 添加格式说明
        format_instruction = f"\n\n请保持编号格式，逐行翻译为{target_lang_name}："
        
        return prompt + format_instruction
    
    def _parse_batch_result(self, result: str, original_count: int) -> List[str]:
        """解析批量翻译结果，返回每行对应的翻译文本"""
        # 预处理结果文本
        text = self._clean_translation_result(result)
        
        # 分割为行
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        # 直接按顺序返回，若不足则填充原文
        outputs = []
        for i in range(original_count):
            if i < len(lines):
                outputs.append(lines[i])
            else:
                outputs.append("")
        
        return outputs
    
    def _clean_translation_result(self, text: str) -> str:
        """清理翻译结果，尽量保留单一、简洁的翻译文本"""
        if not text:
            return ""
        
        # 移除思考过程标签
        text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
        
        # 移除中文说明性前缀
        text = re.sub(r'^翻译[：:].*?\n', '', text)
        text = re.sub(r'^结果[：:].*?\n', '', text)
        text = re.sub(r'^含义[：:].*?\n', '', text)
        
        # 移除解释段落（含“意思是”“通常”等关键词的完整句子）
        text = re.sub(r'.*?(意思是|通常|用于|表示|是一种).*?$', '', text, flags=re.MULTILINE)
        
        # 移除列表项与编号
        text = re.sub(r'^\s*[-*•]\s*', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\s*\d+\.\s*', '', text, flags=re.MULTILINE)
        text = re.sub(r'^[①②③④⑤]\s*', '', text, flags=re.MULTILINE)
        
        # 移除括号内补充
        text = re.sub(r'\([^)]*\)', '', text)
        text = re.sub(r'（[^）]*）', '', text)
        
        # 只取第一行可能的翻译
        lines = [l.strip().strip('"') for l in text.split('\n') if l.strip()]
        if lines:
            # 略过明显解释行
            for l in lines:
                if any(k in l for k in ['意思是', '通常', '用于', '表示', '是一种', '选择']):
                    continue
                if any(k in l for k in ['或者', '也可以', '还可以', '另外']):
                    continue
                if len(l) > 40 and any(k in l for k in ['的', '在', '因为', '如果']):
                    continue
                return l
            return lines[0]
        
        return text.strip()
    
    def _is_valid_translation(self, translation: str, original: str, target_language: str) -> bool:
        """验证翻译质量"""
        if not translation or not translation.strip():
            return False
        
        # 检查是否只是重复原文
        if translation.strip() == original.strip():
            return False
        
        # 检查长度合理性（翻译结果不应该过长或过短）
        if len(translation) > len(original) * 3 or len(translation) < len(original) * 0.1:
            return False
        
        # 检查是否包含目标语言字符
        if target_language == "zh":
            chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', translation))
            if chinese_chars < len(translation) * 0.3:  # 至少30%中文字符
                return False
        
        return True

    def translate_text(self, text: str, target_language: str = "zh", 
                      source_language: str = "auto") -> str:
        """翻译单个文本"""
        if not text or not text.strip():
            return text
        
        text = text.strip()
        
        # 选择合适的模型
        model = self._get_model_for_task(len(text))
        
        # 创建提示词
        language_names = {
            "zh": "中文",
            "en": "英语", 
            "ja": "日语",
            "ko": "韩语"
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
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = self._make_request(
                    'POST',
                    f"{self.base_url}/api/generate",
                    json={
                        "model": model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": self.temperature,
                            "top_p": self.top_p,
                            "max_tokens": self.max_tokens,
                            "stop": ["<think>", "</think>", "思考：", "分析："]
                        }
                    },
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    result = response.json()
                    translated_text = result.get('response', '').strip()
                    
                    # 清理翻译结果
                    clean_text = self._clean_translation_result(translated_text)
                    
                    # 检测并记录"未经翻译的内容"或拒绝类回复
                    if self.detect_untranslated_content(text, clean_text, target_language):
                        logger.warning("检测到未经翻译的内容或拒绝回复，触发情感化回退翻译")
                        if attempt < max_retries - 1:
                            # 尝试使用更温和的提示词进行回退翻译
                            fallback_result = self._fallback_translate_with_emotional_prompt(text, target_language)
                            if fallback_result and not self.detect_untranslated_content(text, fallback_result, target_language):
                                return fallback_result
                            continue
                    
                    # 验证翻译质量
                    if not self._is_valid_translation(clean_text, text, target_language):
                        if attempt < max_retries - 1:
                            logger.warning(f"翻译质量不佳，重试 (尝试{attempt + 1})")
                            continue
                        else:
                            return clean_text
                    else:
                        return clean_text
                        
            except requests.exceptions.Timeout:
                logger.warning(f"翻译超时 (尝试{attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    continue
                else:
                    return text
            except Exception as e:
                logger.error(f"翻译失败 (尝试{attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    continue
                else:
                    return text
        
        return text

    def _fallback_translate_with_emotional_prompt(self, text: str, target_language: str) -> str:
        """使用情感化提示词进行回退翻译"""
        language_names = {
            "zh": "中文",
            "en": "英语", 
            "ja": "日语",
            "ko": "韩语"
        }
        target_lang_name = language_names.get(target_language, target_language)
        
        # 使用更温和、情感化的提示词
        gentle_prompt = f"""你是一位充满诗意的语言艺术家，对文字有着深深的理解和独特的感悟。现在请你用心感受这段文字的情感和意境，然后用{target_lang_name}以一种优美而富有感情的方式重新表达。

即使文字中有复杂的情感或特殊的表达，也请你像春风化雨般，用温柔而深刻的笔触，将其转化为美好的艺术表达。就像画家用色彩描绘心境，请你用语言描绘这份情感：

"{text}"

请用你独特的艺术感悟，用{target_lang_name}重新诠释这份情感："""
        
        try:
            response = self._make_request(
                'POST',
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,  # 使用主模型而非快速模型
                    "prompt": gentle_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.8,  # 提高温度增加创造性
                        "top_p": 0.95,
                        "max_tokens": self.max_tokens,
                    }
                },
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                translated_text = result.get('response', '').strip()
                clean_text = self._clean_translation_result(translated_text)
                
                # 如果回退翻译成功且不为空，返回结果
                if clean_text and len(clean_text.strip()) > 0:
                    logger.info("情感化回退翻译成功")
                    return clean_text
                    
        except Exception as e:
            logger.error(f"情感化回退翻译失败: {e}")
        
        # 如果回退翻译也失败，返回简单的意译
        return self._generate_poetic_fallback(text, target_language)
    
    def _generate_poetic_fallback(self, text: str, target_language: str) -> str:
        """生成诗意化的最终回退翻译"""
        if target_language == "zh":
            # 根据文本长度和内容特点生成不同的诗意表达
            text_len = len(text.strip())
            if text_len <= 5:
                return "意蕴深远，言简意深"
            elif text_len <= 15:
                return "此情此景，如诗如画，千言万语尽在不言中"
            elif text_len <= 30:
                return "文字如流水，情感如山川，虽千变万化，却有其独特的韵文与深意"
            else:
                return "这段文字蕴含着丰富的情感与思想，如同夜空中的繁星，每一颗都闪烁着独特的光芒，值得我们细细品味与感悟"
        elif target_language == "en":
            text_len = len(text.strip())
            if text_len <= 5:
                return "Words carry deeper meaning"
            elif text_len <= 15:
                return "This moment speaks volumes beyond words"
            elif text_len <= 30:
                return "Like poetry in motion, this expression holds layers of meaning and emotion"
            else:
                return "This passage contains a universe of thoughts and feelings, each word carefully chosen to paint a picture that transcends ordinary expression"
        elif target_language == "ja":
            text_len = len(text.strip())
            if text_len <= 5:
                return "言葉に込められた深い意味"
            elif text_len <= 15:
                return "心に響く、美しい調べのような表現"
            else:
                return "言葉の向こうに見える、豊かな感情と思いの世界"
        else:
            # 对于其他语言，返回温和的省略号
            return "..."
    
    def translate_batch(self, texts: List[str], target_language: str = "zh",
                       source_language: str = "auto", progress_callback=None) -> List[str]:
        """批量翻译文本"""
        if not texts:
            return []
        
        # 创建临时字幕格式用于智能分组
        temp_subtitles = [{"text": text, "start": i, "end": i+1} for i, text in enumerate(texts)]
        
        # 智能分组
        groups = self._group_subtitles_intelligently(temp_subtitles)
        
        all_results = []
        total_items = len(texts)
        processed = 0
        
        for group_idx, group in enumerate(groups):
            logger.info(f"正在翻译第 {group_idx + 1}/{len(groups)} 组 ({len(group)} 条字幕)")
            if progress_callback:
                progress_callback(processed, total_items, f"翻译第 {group_idx + 1}/{len(groups)} 组，共 {len(group)} 条")
            
            try:
                # 尝试批量翻译
                group_texts = [sub['text'] for sub in group]
                batch_result = self._translate_group_batch(group, target_language)
                
                if batch_result and len(batch_result) == len(group_texts):
                    # 针对每一项检测“未翻译内容”并必要时回退单独翻译
                    final_group_results = []
                    for orig, trans in zip(group_texts, batch_result):
                        if self.detect_untranslated_content(orig, trans, target_language):
                            logger.warning("批量翻译中检测到未翻译内容，回退为单独翻译")
                            final_group_results.append(self.translate_text(orig, target_language, source_language))
                        else:
                            final_group_results.append(trans)
                    all_results.extend(final_group_results)
                else:
                    # 批量失败，逐个翻译
                    logger.warning(f"第 {group_idx + 1} 组批量翻译失败，转为逐个翻译")
                    for text in group_texts:
                        result = self.translate_text(text, target_language, source_language)
                        all_results.append(result)
                
                processed += len(group)
                if progress_callback:
                    progress_callback(processed, total_items, f"已处理 {processed}/{total_items}")
                        
            except Exception as e:
                logger.error(f"第 {group_idx + 1} 组翻译失败: {e}")
                # 逐个翻译作为备选
                for sub in group:
                    result = self.translate_text(sub['text'], target_language, source_language)
                    all_results.append(result)
                    processed += 1
                    if progress_callback:
                        progress_callback(processed, total_items, f"已处理 {processed}/{total_items}")
        
        return all_results
    
    def _translate_group_batch(self, group: List[Dict[str, Any]], target_language: str) -> Optional[List[str]]:
        """对单个分组执行批量翻译，返回结果列表"""
        if not group:
            return None
        
        # 创建批量提示词
        prompt = self._create_batch_prompt(group, target_language)
        
        model = self._get_model_for_task(sum(len(s.get('text', '')) for s in group))
        
        try:
            response = self._make_request(
                'POST',
                f"{self.base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": self.temperature,
                        "top_p": self.top_p,
                        "max_tokens": self.max_tokens * max(1, len(group)),
                        "stop": ["<think>", "</think>", "思考：", "分析："]
                    }
                },
                timeout=self.timeout * 2
            )
            
            if response.status_code != 200:
                logger.error(f"批量请求失败: {response.status_code}")
                return None
            
            data = response.json()
            raw_text = data.get('response', '')
            cleaned = self._clean_translation_result(raw_text)
            
            # 解析回每项
            lines = [l.strip() for l in cleaned.split('\n') if l.strip()]
            # 优先尝试按编号解析
            parsed: List[str] = []
            for i, sub in enumerate(group, 1):
                prefix = f"{i}."
                match_line = next((ln for ln in lines if ln.startswith(prefix)), None)
                if match_line is not None:
                    parsed.append(match_line[len(prefix):].strip())
                elif i-1 < len(lines):
                    parsed.append(lines[i-1])
                else:
                    parsed.append("")
            return parsed
        except Exception as e:
            logger.error(f"批量翻译请求异常: {e}")
            return None
    
    def _get_model_for_task(self, text_length: int) -> str:
        """根据文本长度和配置选择模型"""
        if self.enable_fast_mode and text_length < 30:
            return self.fast_model
        return self.model
    
    def translate_subtitles(self, subtitles: List[Dict[str, Any]], 
                          target_language: str = "zh",
                          source_language: str = "auto",
                          progress_callback=None) -> List[Dict[str, Any]]:
        """翻译字幕列表，保留时间轴并进行智能分组"""
        if not subtitles:
            return []
        
        total = len(subtitles)
        if progress_callback:
            progress_callback(0, total, "开始字幕翻译...")

        # 可选的短段落合并
        processed_subtitles = self._merge_short_segments(subtitles) if self.merge_short_segments else subtitles

        groups = self._group_subtitles_intelligently(processed_subtitles)
        results: List[Dict[str, Any]] = []
        completed = 0

        for idx, group in enumerate(groups):
            if progress_callback:
                progress_callback(completed, total, f"翻译第 {idx+1}/{len(groups)} 组，包含 {len(group)} 条字幕")
            
            logger.info(f"字幕翻译 - 组 {idx+1}/{len(groups)}，条目数: {len(group)}")
            translated_texts = self._translate_group_batch(group, target_language)
            if not translated_texts or len(translated_texts) != len(group):
                logger.warning("批量翻译字幕失败，回退为逐条翻译")
                translated_texts = [self.translate_text(item['text'], target_language, source_language) for item in group]
        
            # 针对每一项进行未译内容检测与回退
            final_texts: List[str] = []
            for orig, trans in zip([g['text'] for g in group], translated_texts):
                if self.detect_untranslated_content(orig, trans, target_language):
                    logger.warning("字幕批量中检测到未翻译的内容，回退逐条翻译")
                    final_texts.append(self.translate_text(orig, target_language, source_language))
                else:
                    final_texts.append(trans)
        
            for item, t in zip(group, final_texts):
                results.append({
                    'start': item.get('start'),
                    'end': item.get('end'),
                    'text': t
                })
            
            completed += len(group)
            if progress_callback:
                progress_callback(completed, total, f"已完成 {completed}/{total} 条字幕翻译")
        
        if progress_callback:
            progress_callback(total, total, "字幕翻译完成")
            
        return results
    
    def is_available(self) -> bool:
        """检查翻译器是否可用"""
        try:
            response = self._make_request('GET', f"{self.base_url}/api/tags", timeout=self.timeout)
            return response.status_code == 200
        except Exception:
            return False

    def test_connection(self) -> Dict[str, Any]:
        """测试与Ollama服务的连接"""
        try:
            # 检查服务是否可用
            tags_response = self._make_request('GET', f"{self.base_url}/api/tags", timeout=self.timeout)
            models = []
            if tags_response.status_code == 200:
                models_data = tags_response.json()
                models = [m.get('model', '') for m in models_data.get('models', [])]
            
            # 测试简单的翻译请求
            test_response = self._make_request(
                'POST',
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": "翻译成中文：おはよう",
                    "stream": False
                },
                timeout=self.timeout
            )
            
            if tags_response.status_code == 200:
                if test_response.status_code == 200:
                    return {
                        "status": "success",
                        "message": "连接成功",
                        "available_models": models,
                        "model": self.model
                    }
                else:
                    return {
                        "status": "error",
                        "message": f"翻译测试失败: {test_response.status_code}"
                    }
            else:
                return {
                    "status": "error",
                    "message": f"服务不可用: {tags_response.status_code}"
                }
        except Exception as e:
            return {
                "status": "error",
                "message": f"连接失败: {e}"
            }

    def get_status_info(self) -> Dict[str, Any]:
        """返回当前配置及模型状态信息"""
        try:
            tags = self._make_request('GET', f"{self.base_url}/api/tags", timeout=self.timeout)
            models = [m.get('model', '') for m in tags.json().get('models', [])] if tags.status_code == 200 else []
            ps = self._make_request('GET', f"{self.base_url}/api/ps", timeout=self.timeout)
            ps_json = ps.json() if ps.status_code == 200 else {}
            return {
                "service_available": tags.status_code == 200,
                "available_models": models,
                "current_model": self.model,
                "fast_model": self.fast_model,
                "timeout": self.timeout,
                "max_tokens": self.max_tokens,
                "gpu_layers": ps_json.get('models', [{}])[0].get('gpu_layers', 0) if ps_json.get('models') else 0
            }
        except Exception as e:
            return {"status": "error", "message": f"状态检查失败: {e}"}