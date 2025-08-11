import json
import os
from typing import Dict, Any

class Config:
    def __init__(self, config_path: str = "config.json"):
        self.config_path = config_path
        self._config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                # 返回默认配置
                return self._get_default_config()
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "whisper": {
                "model": "base",
                "device": "cpu",
                "quality_mode": "balanced",
                "enable_sentence_split": True,
                "max_sentence_duration": 8.0,
                "max_sentence_chars": 50,
                "word_timestamps": False
            },
            "translator": {
                "default": "ollama",
                "ollama": {
                    "base_url": "http://localhost:11434",
                    "model": "gemma3:12b",
                    "fast_model": "qwen3:8b",
                    "enable_fast_mode": True,
                    "timeout": 30,
                    "max_tokens": 1000
                },
                "openai": {
                    "api_key": "",
                    "model": "gpt-3.5-turbo",
                    "base_url": "https://api.openai.com/v1"
                },
                "google": {
                    "api_key": "",
                    "project_id": ""
                }
            }
        }
    
    def get(self, key: str, default=None):
        """获取配置值，支持点号分隔的嵌套键"""
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any):
        """设置配置值，支持点号分隔的嵌套键"""
        keys = key.split('.')
        config = self._config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    def save(self):
        """保存配置到文件"""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置文件失败: {e}")
    
    @property
    def whisper_config(self) -> Dict[str, Any]:
        """获取Whisper配置"""
        return self.get('whisper', {})
    
    @property
    def translator_config(self) -> Dict[str, Any]:
        """获取翻译器配置"""
        return self.get('translator', {})
    
    def get_translator_config(self, translator_name: str) -> Dict[str, Any]:
        """获取指定翻译器的配置"""
        return self.get(f'translator.{translator_name}', {})
    
    def update_translator_config(self, translator_name: str, config: Dict[str, Any]):
        """更新指定翻译器的配置"""
        self.set(f'translator.{translator_name}', config)
    
    def get_whisper_config(self) -> Dict[str, Any]:
        """获取Whisper配置"""
        return self.get('whisper', {})
    
    def update_whisper_config(self, config: Dict[str, Any]):
        """更新Whisper配置（合并而非整体覆盖）"""
        current = self.get('whisper', {}) or {}
        merged = {**current, **(config or {})}
        self.set('whisper', merged)
    
    def reset_to_default(self):
        """重置为默认配置"""
        self._config = self._get_default_config()

# 全局配置实例
config = Config()