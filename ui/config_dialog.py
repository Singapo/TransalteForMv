"""
配置对话框 - 允许用户编辑翻译设置
"""

import sys
import json
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, 
                             QWidget, QLabel, QTextEdit, QLineEdit, QSpinBox, 
                             QDoubleSpinBox, QCheckBox, QPushButton, QMessageBox,
                             QFormLayout, QGroupBox)
from PyQt5.QtCore import Qt


class ConfigDialog(QDialog):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("配置设置")
        self.setModal(True)
        self.resize(800, 600)
        
        self.init_ui()
        self.load_config()
    
    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)
        
        # Ollama配置标签页
        self.create_ollama_tab()
        
        # 增强版Ollama配置标签页
        self.create_enhanced_ollama_tab()
        
        # OpenAI配置标签页
        self.create_openai_tab()
        
        # Google配置标签页
        self.create_google_tab()
        
        # Whisper配置标签页
        self.create_whisper_tab()
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.save_button = QPushButton("保存")
        self.save_button.clicked.connect(self.save_config)
        
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.reject)
        
        self.reset_button = QPushButton("重置为默认")
        self.reset_button.clicked.connect(self.reset_to_default)
        
        button_layout.addWidget(self.reset_button)
        button_layout.addStretch()
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.save_button)
        
        layout.addLayout(button_layout)
    
    def create_ollama_tab(self):
        """创建Ollama配置标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 基本设置
        basic_group = QGroupBox("基本设置")
        basic_layout = QFormLayout(basic_group)
        
        self.ollama_base_url = QLineEdit()
        basic_layout.addRow("服务地址:", self.ollama_base_url)
        
        self.ollama_model = QLineEdit()
        basic_layout.addRow("主模型:", self.ollama_model)
        
        self.ollama_fast_model = QLineEdit()
        basic_layout.addRow("快速模型:", self.ollama_fast_model)
        
        self.ollama_enable_fast_mode = QCheckBox("启用快速模式")
        basic_layout.addRow("", self.ollama_enable_fast_mode)
        
        layout.addWidget(basic_group)
        
        # 参数设置
        params_group = QGroupBox("生成参数")
        params_layout = QFormLayout(params_group)
        
        self.ollama_temperature = QDoubleSpinBox()
        self.ollama_temperature.setRange(0.0, 2.0)
        self.ollama_temperature.setSingleStep(0.1)
        self.ollama_temperature.setDecimals(1)
        params_layout.addRow("Temperature:", self.ollama_temperature)
        
        self.ollama_top_p = QDoubleSpinBox()
        self.ollama_top_p.setRange(0.0, 1.0)
        self.ollama_top_p.setSingleStep(0.1)
        self.ollama_top_p.setDecimals(1)
        params_layout.addRow("Top P:", self.ollama_top_p)
        
        self.ollama_max_tokens = QSpinBox()
        self.ollama_max_tokens.setRange(100, 8192)
        params_layout.addRow("最大Token数:", self.ollama_max_tokens)
        
        self.ollama_timeout = QSpinBox()
        self.ollama_timeout.setRange(10, 300)
        self.ollama_timeout.setSuffix(" 秒")
        params_layout.addRow("超时时间:", self.ollama_timeout)
        
        layout.addWidget(params_group)
        
        # 提示词设置
        prompt_group = QGroupBox("提示词设置")
        prompt_layout = QVBoxLayout(prompt_group)
        
        prompt_layout.addWidget(QLabel("单条翻译提示词模板:"))
        self.ollama_custom_prompt = QTextEdit()
        self.ollama_custom_prompt.setMaximumHeight(120)
        prompt_layout.addWidget(self.ollama_custom_prompt)
        
        prompt_layout.addWidget(QLabel("批量翻译提示词模板:"))
        self.ollama_batch_prompt = QTextEdit()
        self.ollama_batch_prompt.setMaximumHeight(120)
        prompt_layout.addWidget(self.ollama_batch_prompt)
        
        # 添加提示词说明
        help_label = QLabel("提示词变量说明:\n"
                           "• {target_language} - 目标语言\n"
                           "• {text} - 要翻译的文本\n"
                           "• {source_language} - 源语言（可选）")
        help_label.setStyleSheet("color: #666; font-size: 12px;")
        prompt_layout.addWidget(help_label)
        
        layout.addWidget(prompt_group)
        
        self.tab_widget.addTab(tab, "Ollama")
    
    def create_enhanced_ollama_tab(self):
        """创建增强版Ollama配置标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 基本设置
        basic_group = QGroupBox("基本设置")
        basic_layout = QFormLayout(basic_group)
        
        self.enhanced_ollama_base_url = QLineEdit()
        basic_layout.addRow("服务地址:", self.enhanced_ollama_base_url)
        
        self.enhanced_ollama_model = QLineEdit()
        basic_layout.addRow("主模型:", self.enhanced_ollama_model)
        
        self.enhanced_ollama_fast_model = QLineEdit()
        basic_layout.addRow("快速模型:", self.enhanced_ollama_fast_model)
        
        self.enhanced_ollama_enable_fast_mode = QCheckBox("启用快速模式")
        basic_layout.addRow("", self.enhanced_ollama_enable_fast_mode)
        
        layout.addWidget(basic_group)
        
        # 参数设置
        params_group = QGroupBox("生成参数")
        params_layout = QFormLayout(params_group)
        
        self.enhanced_ollama_temperature = QDoubleSpinBox()
        self.enhanced_ollama_temperature.setRange(0.0, 2.0)
        self.enhanced_ollama_temperature.setSingleStep(0.1)
        self.enhanced_ollama_temperature.setDecimals(1)
        params_layout.addRow("Temperature:", self.enhanced_ollama_temperature)
        
        self.enhanced_ollama_top_p = QDoubleSpinBox()
        self.enhanced_ollama_top_p.setRange(0.0, 1.0)
        self.enhanced_ollama_top_p.setSingleStep(0.1)
        self.enhanced_ollama_top_p.setDecimals(1)
        params_layout.addRow("Top P:", self.enhanced_ollama_top_p)
        
        self.enhanced_ollama_max_tokens = QSpinBox()
        self.enhanced_ollama_max_tokens.setRange(100, 8192)
        params_layout.addRow("最大Token数:", self.enhanced_ollama_max_tokens)
        
        self.enhanced_ollama_timeout = QSpinBox()
        self.enhanced_ollama_timeout.setRange(10, 300)
        self.enhanced_ollama_timeout.setSuffix(" 秒")
        params_layout.addRow("超时时间:", self.enhanced_ollama_timeout)
        
        layout.addWidget(params_group)
        
        # 提示词设置
        prompt_group = QGroupBox("提示词设置")
        prompt_layout = QVBoxLayout(prompt_group)
        
        prompt_layout.addWidget(QLabel("单条翻译提示词模板:"))
        self.enhanced_ollama_custom_prompt = QTextEdit()
        self.enhanced_ollama_custom_prompt.setMaximumHeight(150)
        prompt_layout.addWidget(self.enhanced_ollama_custom_prompt)
        
        prompt_layout.addWidget(QLabel("批量翻译提示词模板:"))
        self.enhanced_ollama_batch_prompt = QTextEdit()
        self.enhanced_ollama_batch_prompt.setMaximumHeight(150)
        prompt_layout.addWidget(self.enhanced_ollama_batch_prompt)
        
        # 添加提示词说明
        help_label = QLabel("提示词变量说明:\n"
                           "• {target_language} - 目标语言\n"
                           "• {text} - 要翻译的文本\n"
                           "• {source_language} - 源语言（可选）\n\n"
                           "注意：增强版翻译器包含拒绝处理回退及智能分组功能")
        help_label.setStyleSheet("color: #666; font-size: 12px;")
        prompt_layout.addWidget(help_label)
        
        layout.addWidget(prompt_group)
        
        self.tab_widget.addTab(tab, "Enhanced Ollama")
    
    def create_openai_tab(self):
        """创建OpenAI配置标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 基本设置
        basic_group = QGroupBox("基本设置")
        basic_layout = QFormLayout(basic_group)
        
        self.openai_api_key = QLineEdit()
        self.openai_api_key.setEchoMode(QLineEdit.Password)
        basic_layout.addRow("API Key:", self.openai_api_key)
        
        self.openai_base_url = QLineEdit()
        basic_layout.addRow("API地址:", self.openai_base_url)
        
        self.openai_model = QLineEdit()
        basic_layout.addRow("模型:", self.openai_model)
        
        layout.addWidget(basic_group)
        
        # 参数设置
        params_group = QGroupBox("生成参数")
        params_layout = QFormLayout(params_group)
        
        self.openai_temperature = QDoubleSpinBox()
        self.openai_temperature.setRange(0.0, 2.0)
        self.openai_temperature.setSingleStep(0.1)
        self.openai_temperature.setDecimals(1)
        params_layout.addRow("Temperature:", self.openai_temperature)
        
        self.openai_max_tokens = QSpinBox()
        self.openai_max_tokens.setRange(100, 8192)
        params_layout.addRow("最大Token数:", self.openai_max_tokens)
        
        layout.addWidget(params_group)
        
        self.tab_widget.addTab(tab, "OpenAI")
    
    def create_google_tab(self):
        """创建Google配置标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 基本设置
        basic_group = QGroupBox("基本设置")
        basic_layout = QFormLayout(basic_group)
        
        self.google_timeout = QSpinBox()
        self.google_timeout.setRange(5, 60)
        self.google_timeout.setSuffix(" 秒")
        basic_layout.addRow("超时时间:", self.google_timeout)
        
        layout.addWidget(basic_group)
        
        # 说明
        info_label = QLabel("Google Translate 使用免费的在线翻译服务，无需配置API密钥。")
        info_label.setStyleSheet("color: #666; font-style: italic;")
        layout.addWidget(info_label)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "Google")
    
    def create_whisper_tab(self):
        """创建Whisper配置标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 基本设置
        basic_group = QGroupBox("基本设置")
        basic_layout = QFormLayout(basic_group)
        
        self.whisper_model = QLineEdit()
        basic_layout.addRow("模型:", self.whisper_model)
        
        self.whisper_language = QLineEdit()
        basic_layout.addRow("语言:", self.whisper_language)
        
        layout.addWidget(basic_group)
        
        self.tab_widget.addTab(tab, "Whisper")
    
    def load_config(self):
        """加载配置到界面"""
        # Ollama配置
        ollama_config = self.config.get_translator_config("ollama")
        self.ollama_base_url.setText(ollama_config.get("base_url", ""))
        self.ollama_model.setText(ollama_config.get("model", ""))
        self.ollama_fast_model.setText(ollama_config.get("fast_model", ""))
        self.ollama_enable_fast_mode.setChecked(ollama_config.get("enable_fast_mode", False))
        self.ollama_temperature.setValue(ollama_config.get("temperature", 0.3))
        self.ollama_top_p.setValue(ollama_config.get("top_p", 0.9))
        self.ollama_max_tokens.setValue(ollama_config.get("max_tokens", 2048))
        self.ollama_timeout.setValue(ollama_config.get("timeout", 30))
        self.ollama_custom_prompt.setPlainText(ollama_config.get("custom_prompt", ""))
        self.ollama_batch_prompt.setPlainText(ollama_config.get("batch_prompt", ""))
        
        # 增强版Ollama配置
        enhanced_ollama_config = self.config.get_translator_config("enhanced_ollama")
        self.enhanced_ollama_base_url.setText(enhanced_ollama_config.get("base_url", ""))
        self.enhanced_ollama_model.setText(enhanced_ollama_config.get("model", ""))
        self.enhanced_ollama_fast_model.setText(enhanced_ollama_config.get("fast_model", ""))
        self.enhanced_ollama_enable_fast_mode.setChecked(enhanced_ollama_config.get("enable_fast_mode", False))
        self.enhanced_ollama_temperature.setValue(enhanced_ollama_config.get("temperature", 0.3))
        self.enhanced_ollama_top_p.setValue(enhanced_ollama_config.get("top_p", 0.9))
        self.enhanced_ollama_max_tokens.setValue(enhanced_ollama_config.get("max_tokens", 2048))
        self.enhanced_ollama_timeout.setValue(enhanced_ollama_config.get("timeout", 30))
        self.enhanced_ollama_custom_prompt.setPlainText(enhanced_ollama_config.get("custom_prompt", ""))
        self.enhanced_ollama_batch_prompt.setPlainText(enhanced_ollama_config.get("batch_prompt", ""))
        
        # OpenAI配置
        openai_config = self.config.get_translator_config("openai")
        self.openai_api_key.setText(openai_config.get("api_key", ""))
        self.openai_base_url.setText(openai_config.get("base_url", ""))
        self.openai_model.setText(openai_config.get("model", ""))
        self.openai_temperature.setValue(openai_config.get("temperature", 0.3))
        self.openai_max_tokens.setValue(openai_config.get("max_tokens", 2048))
        
        # Google配置
        google_config = self.config.get_translator_config("google")
        self.google_timeout.setValue(google_config.get("timeout", 10))
        
        # Whisper配置
        whisper_config = self.config.get_whisper_config()
        self.whisper_model.setText(whisper_config.get("model", ""))
        self.whisper_language.setText(whisper_config.get("language", ""))
    
    def save_config(self):
        """保存配置"""
        try:
            # 更新Ollama配置
            ollama_config = {
                "base_url": self.ollama_base_url.text(),
                "model": self.ollama_model.text(),
                "fast_model": self.ollama_fast_model.text(),
                "enable_fast_mode": self.ollama_enable_fast_mode.isChecked(),
                "temperature": self.ollama_temperature.value(),
                "top_p": self.ollama_top_p.value(),
                "max_tokens": self.ollama_max_tokens.value(),
                "timeout": self.ollama_timeout.value(),
                "custom_prompt": self.ollama_custom_prompt.toPlainText(),
                "batch_prompt": self.ollama_batch_prompt.toPlainText()
            }
            self.config.update_translator_config("ollama", ollama_config)
            
            # 更新增强版Ollama配置
            enhanced_ollama_config = {
                "base_url": self.enhanced_ollama_base_url.text(),
                "model": self.enhanced_ollama_model.text(),
                "fast_model": self.enhanced_ollama_fast_model.text(),
                "enable_fast_mode": self.enhanced_ollama_enable_fast_mode.isChecked(),
                "temperature": self.enhanced_ollama_temperature.value(),
                "top_p": self.enhanced_ollama_top_p.value(),
                "max_tokens": self.enhanced_ollama_max_tokens.value(),
                "timeout": self.enhanced_ollama_timeout.value(),
                "custom_prompt": self.enhanced_ollama_custom_prompt.toPlainText(),
                "batch_prompt": self.enhanced_ollama_batch_prompt.toPlainText()
            }
            self.config.update_translator_config("enhanced_ollama", enhanced_ollama_config)
            
            # 更新OpenAI配置
            openai_config = {
                "api_key": self.openai_api_key.text(),
                "base_url": self.openai_base_url.text(),
                "model": self.openai_model.text(),
                "temperature": self.openai_temperature.value(),
                "max_tokens": self.openai_max_tokens.value()
            }
            self.config.update_translator_config("openai", openai_config)
            
            # 更新Google配置
            google_config = {
                "timeout": self.google_timeout.value()
            }
            self.config.update_translator_config("google", google_config)
            
            # 更新Whisper配置
            whisper_config = {
                "model": self.whisper_model.text(),
                "language": self.whisper_language.text()
            }
            self.config.update_whisper_config(whisper_config)
            
            # 保存配置文件
            self.config.save()
            
            QMessageBox.information(self, "成功", "配置已保存！")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存配置失败：{str(e)}")
    
    def reset_to_default(self):
        """重置为默认配置"""
        reply = QMessageBox.question(self, "确认", "确定要重置为默认配置吗？这将覆盖所有当前设置。",
                                   QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            # 重置配置
            self.config.reset_to_default()
            self.load_config()
            QMessageBox.information(self, "成功", "已重置为默认配置！")


if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from utils.config import Config
    
    app = QApplication(sys.argv)
    config = Config()
    dialog = ConfigDialog(config)
    dialog.show()
    sys.exit(app.exec_())