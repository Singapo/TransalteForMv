import sys
import os
import threading
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                            QWidget, QPushButton, QLabel, QLineEdit, QTextEdit, 
                            QComboBox, QProgressBar, QFileDialog, QMessageBox,
                            QGroupBox, QSplitter)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

from core.audio_extractor import AudioExtractor
from core.subtitle_extractor import SubtitleExtractor
from core.subtitle_manager import SubtitleManager
from core.translator_factory import TranslatorManager
from utils.config import config
from ui.config_dialog import ConfigDialog

class SimpleWorkerThread(QThread):
    """简化工作线程"""
    progress_updated = pyqtSignal(int)
    status_updated = pyqtSignal(str)
    finished = pyqtSignal(object)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, video_path, language="ja", quality_mode="balanced", 
                 target_language="zh", translator_type="ollama"):
        super().__init__()
        self.video_path = video_path
        self.language = language
        self.quality_mode = quality_mode
        self.target_language = target_language
        self.translator_type = translator_type
    
    def run(self):
        try:
            # 步骤1: 提取音频
            self.status_updated.emit("正在提取音频...")
            self.progress_updated.emit(10)
            
            audio_extractor = AudioExtractor()
            base_name = os.path.splitext(os.path.basename(self.video_path))[0]
            audio_path = f"temp_{base_name}.wav"
            
            success = audio_extractor.extract_audio(self.video_path, audio_path)
            if not success:
                raise Exception("音频提取失败")
            
            # 步骤2: 提取字幕
            self.status_updated.emit("正在提取字幕...")
            self.progress_updated.emit(30)
            
            subtitle_extractor = SubtitleExtractor(config)
            subtitles = subtitle_extractor.extract_subtitle_with_quality_options(
                audio_path, self.language, self.quality_mode
            )
            
            self.progress_updated.emit(60)
            
            # 步骤3: 翻译字幕
            self.status_updated.emit("正在翻译字幕...")
            self.progress_updated.emit(60)
            
            translator_manager = TranslatorManager(config.translator_config)
            translator = translator_manager.get_translator(self.translator_type)
            
            if translator and translator.is_available():
                # 定义进度回调，将核心进度映射到UI
                def progress_callback(current, total, status):
                    try:
                        percent = int((current / total) * 100) if total else 0
                        self.status_updated.emit(status)
                        self.progress_updated.emit(min(max(percent, 0), 99))
                    except Exception:
                        pass
                translated_subtitles = translator.translate_subtitles(
                    subtitles, self.target_language, progress_callback=progress_callback
                )
            else:
                translated_subtitles = subtitles  # 如果翻译器不可用，返回原字幕
            
            # 由回调控制进度，保持当前值，最终会在完成时设置为100
            
            # 清理临时文件
            if os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                except:
                    pass
            
            self.progress_updated.emit(100)
            self.finished.emit({
                "original_subtitles": subtitles,
                "translated_subtitles": translated_subtitles
            })
            
        except Exception as e:
            self.error_occurred.emit(str(e))

class SimpleMainWindow(QMainWindow):
    """简化版主窗口"""
    
    def __init__(self):
        super().__init__()
        self.original_subtitles = []
        self.translated_subtitles = []
        self.current_file_path = ""
        
        self.subtitle_manager = SubtitleManager()
        
        self.init_ui()
        self.setup_connections()
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("字幕提取翻译工具 - 简化版")
        self.setGeometry(150, 150, 900, 700)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 文件选择区域
        self.create_file_section(main_layout)
        
        # 设置区域
        self.create_settings_section(main_layout)
        
        # 操作按钮区域
        self.create_action_section(main_layout)
        
        # 进度和状态区域
        self.create_progress_section(main_layout)
        
        # 字幕预览区域
        self.create_preview_section(main_layout)
        
        # 导出区域
        self.create_export_section(main_layout)
    
    def create_file_section(self, parent_layout):
        """创建文件选择区域"""
        file_group = QGroupBox("1. 选择文件")
        file_layout = QVBoxLayout(file_group)
        
        # 文件路径输入
        path_layout = QHBoxLayout()
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setPlaceholderText("选择视频或音频文件...")
        self.browse_button = QPushButton("浏览文件")
        self.browse_button.setMinimumHeight(35)
        
        path_layout.addWidget(self.file_path_edit)
        path_layout.addWidget(self.browse_button)
        file_layout.addLayout(path_layout)
        
        parent_layout.addWidget(file_group)
    
    def create_settings_section(self, parent_layout):
        """创建设置区域"""
        settings_group = QGroupBox("2. 设置选项")
        settings_layout = QVBoxLayout(settings_group)
        
        # 第一行：源语言和质量模式
        row1_layout = QHBoxLayout()
        
        # 源语言
        row1_layout.addWidget(QLabel("源语言:"))
        self.language_combo = QComboBox()
        self.language_combo.addItems([
            "日语 (ja)",
            "英语 (en)", 
            "中文 (zh)",
            "韩语 (ko)",
            "自动检测 (auto)"
        ])
        row1_layout.addWidget(self.language_combo)
        
        row1_layout.addWidget(QLabel("  质量模式:"))
        self.quality_combo = QComboBox()
        self.quality_combo.addItems([
            "极速模式",
            "平衡模式",
            "高质量模式", 
            "最佳质量模式"
        ])
        self.quality_combo.setCurrentIndex(1)  # 默认平衡模式
        row1_layout.addWidget(self.quality_combo)
        
        settings_layout.addLayout(row1_layout)
        
        # 第二行：翻译器和目标语言
        row2_layout = QHBoxLayout()
        
        # 翻译器
        row2_layout.addWidget(QLabel("翻译器:"))
        self.translator_combo = QComboBox()
        self.translator_combo.addItems([
            "Ollama翻译",
            "OpenAI翻译",
            "Google翻译"
        ])
        row2_layout.addWidget(self.translator_combo)
        
        row2_layout.addWidget(QLabel("  目标语言:"))
        self.target_language_combo = QComboBox()
        self.target_language_combo.addItems([
            "中文 (zh)",
            "英语 (en)",
            "日语 (ja)",
            "韩语 (ko)"
        ])
        row2_layout.addWidget(self.target_language_combo)
        
        settings_layout.addLayout(row2_layout)
        
        parent_layout.addWidget(settings_group)
    
    def create_action_section(self, parent_layout):
        """创建操作按钮区域"""
        action_group = QGroupBox("3. 执行操作")
        action_layout = QHBoxLayout(action_group)
        
        self.process_button = QPushButton("一键处理")
        self.process_button.setMinimumHeight(40)
        self.process_button.setEnabled(False)
        self.process_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        
        self.test_button = QPushButton("测试翻译器")
        self.test_button.setMinimumHeight(40)
        
        self.config_button = QPushButton("配置设置")
        self.config_button.setMinimumHeight(40)
        self.config_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        
        action_layout.addWidget(self.process_button)
        action_layout.addWidget(self.test_button)
        action_layout.addWidget(self.config_button)
        action_layout.addStretch()
        
        parent_layout.addWidget(action_group)
    
    def create_progress_section(self, parent_layout):
        """创建进度和状态区域"""
        progress_group = QGroupBox("4. 处理进度")
        progress_layout = QVBoxLayout(progress_group)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimumHeight(25)
        progress_layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: #666; font-size: 12px;")
        progress_layout.addWidget(self.status_label)
        
        parent_layout.addWidget(progress_group)
    
    def create_preview_section(self, parent_layout):
        """创建字幕预览区域"""
        preview_group = QGroupBox("5. 字幕预览")
        preview_layout = QVBoxLayout(preview_group)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        
        # 原文预览
        original_widget = QWidget()
        original_layout = QVBoxLayout(original_widget)
        original_layout.addWidget(QLabel("原文字幕:"))
        self.original_text = QTextEdit()
        self.original_text.setReadOnly(True)
        self.original_text.setMaximumHeight(200)
        original_layout.addWidget(self.original_text)
        
        # 翻译预览
        translated_widget = QWidget()
        translated_layout = QVBoxLayout(translated_widget)
        translated_layout.addWidget(QLabel("翻译字幕:"))
        self.translated_text = QTextEdit()
        self.translated_text.setReadOnly(True)
        self.translated_text.setMaximumHeight(200)
        translated_layout.addWidget(self.translated_text)
        
        splitter.addWidget(original_widget)
        splitter.addWidget(translated_widget)
        splitter.setSizes([450, 450])
        
        preview_layout.addWidget(splitter)
        parent_layout.addWidget(preview_group)
    
    def create_export_section(self, parent_layout):
        """创建导出区域"""
        export_group = QGroupBox("6. 导出字幕")
        export_layout = QHBoxLayout(export_group)
        
        self.save_original_button = QPushButton("保存原文字幕")
        self.save_original_button.setEnabled(False)
        
        self.save_translated_button = QPushButton("保存翻译字幕")
        self.save_translated_button.setEnabled(False)
        
        self.save_both_button = QPushButton("保存双语字幕")
        self.save_both_button.setEnabled(False)
        
        export_layout.addWidget(self.save_original_button)
        export_layout.addWidget(self.save_translated_button)
        export_layout.addWidget(self.save_both_button)
        export_layout.addStretch()
        
        parent_layout.addWidget(export_group)
    
    def setup_connections(self):
        """设置信号连接"""
        self.browse_button.clicked.connect(self.browse_file)
        self.process_button.clicked.connect(self.process_video)
        self.test_button.clicked.connect(self.test_translator)
        self.config_button.clicked.connect(self.open_config_dialog)
        
        self.save_original_button.clicked.connect(self.save_original_subtitle)
        self.save_translated_button.clicked.connect(self.save_translated_subtitle)
        self.save_both_button.clicked.connect(self.save_both_subtitles)
        
        # 文件路径变化时启用/禁用按钮
        self.file_path_edit.textChanged.connect(self.on_file_path_changed)
    
    def browse_file(self):
        """浏览文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择视频或音频文件",
            "",
            "视频文件 (*.mp4 *.avi *.mov *.mkv);;音频文件 (*.wav *.mp3 *.m4a);;所有文件 (*)"
        )
        
        if file_path:
            self.file_path_edit.setText(file_path)
            self.current_file_path = file_path
    
    def on_file_path_changed(self):
        """文件路径变化时的处理"""
        has_file = bool(self.file_path_edit.text().strip())
        self.process_button.setEnabled(has_file)
    
    def get_language_code(self, language_text):
        """从显示文本获取语言代码"""
        mapping = {
            "日语 (ja)": "ja",
            "英语 (en)": "en", 
            "中文 (zh)": "zh",
            "韩语 (ko)": "ko",
            "自动检测 (auto)": "auto"
        }
        return mapping.get(language_text, "ja")
    
    def get_quality_mode(self, quality_text):
        """从显示文本获取质量模式"""
        mapping = {
            "极速模式": "fast",
            "平衡模式": "balanced",
            "高质量模式": "good",
            "最佳质量模式": "best"
        }
        return mapping.get(quality_text, "balanced")
    
    def get_translator_type(self, translator_text):
        """从显示文本获取翻译器类型"""
        mapping = {
            "Ollama翻译": "ollama",  # 使用标准ollama翻译器
            "OpenAI翻译": "openai",
            "Google翻译": "google"
        }
        return mapping.get(translator_text, "ollama")  # 默认使用ollama
    
    def get_target_language_code(self, language_text):
        """从显示文本获取目标语言代码"""
        mapping = {
            "中文 (zh)": "zh",
            "英语 (en)": "en",
            "日语 (ja)": "ja",
            "韩语 (ko)": "ko"
        }
        return mapping.get(language_text, "zh")
    
    def process_video(self):
        """处理视频"""
        if not self.current_file_path:
            QMessageBox.warning(self, "警告", "请先选择文件")
            return
        
        # 获取设置
        language = self.get_language_code(self.language_combo.currentText())
        quality_mode = self.get_quality_mode(self.quality_combo.currentText())
        translator_type = self.get_translator_type(self.translator_combo.currentText())
        target_language = self.get_target_language_code(self.target_language_combo.currentText())
        
        # 创建工作线程
        self.worker = SimpleWorkerThread(
            self.current_file_path,
            language,
            quality_mode,
            target_language,
            translator_type
        )
        
        self.worker.progress_updated.connect(self.progress_bar.setValue)
        self.worker.status_updated.connect(self.status_label.setText)
        self.worker.finished.connect(self.on_process_finished)
        self.worker.error_occurred.connect(self.on_error)
        
        # 禁用按钮
        self.process_button.setEnabled(False)
        self.browse_button.setEnabled(False)
        
        self.worker.start()
    
    def on_process_finished(self, result):
        """处理完成"""
        self.original_subtitles = result["original_subtitles"]
        self.translated_subtitles = result["translated_subtitles"]
        
        # 更新预览
        self.update_preview()
        
        # 启用导出按钮
        self.save_original_button.setEnabled(True)
        self.save_translated_button.setEnabled(True)
        self.save_both_button.setEnabled(True)
        
        # 重新启用操作按钮
        self.process_button.setEnabled(True)
        self.browse_button.setEnabled(True)
        
        self.status_label.setText("处理完成")
        self.progress_bar.setValue(0)
        
        QMessageBox.information(
            self, 
            "完成", 
            f"处理完成！\n原文字幕: {len(self.original_subtitles)} 条\n翻译字幕: {len(self.translated_subtitles)} 条"
        )
    
    def update_preview(self):
        """更新预览"""
        # 更新原文预览
        original_text = ""
        for i, subtitle in enumerate(self.original_subtitles[:10]):  # 只显示前10条
            start_time = self.subtitle_manager.format_time(subtitle['start'])
            end_time = self.subtitle_manager.format_time(subtitle['end'])
            original_text += f"{i+1}. [{start_time} --> {end_time}]\n{subtitle['text']}\n\n"
        
        if len(self.original_subtitles) > 10:
            original_text += f"... 还有 {len(self.original_subtitles) - 10} 条字幕"
        
        self.original_text.setText(original_text)
        
        # 更新翻译预览
        translated_text = ""
        for i, subtitle in enumerate(self.translated_subtitles[:10]):  # 只显示前10条
            start_time = self.subtitle_manager.format_time(subtitle['start'])
            end_time = self.subtitle_manager.format_time(subtitle['end'])
            translated_text += f"{i+1}. [{start_time} --> {end_time}]\n{subtitle['text']}\n\n"
        
        if len(self.translated_subtitles) > 10:
            translated_text += f"... 还有 {len(self.translated_subtitles) - 10} 条字幕"
        
        self.translated_text.setText(translated_text)
    
    def test_translator(self):
        """测试翻译器"""
        translator_type = self.get_translator_type(self.translator_combo.currentText())
        
        try:
            translator_manager = TranslatorManager(config.translator_config)
            translator = translator_manager.get_translator(translator_type)
            
            if translator:
                if hasattr(translator, 'test_connection'):
                    result = translator.test_connection()
                    if result['status'] == 'success':
                        QMessageBox.information(self, "测试成功", f"翻译器 {translator_type} 连接正常")
                    else:
                        QMessageBox.warning(self, "测试失败", f"翻译器 {translator_type} 连接失败:\n{result['message']}")
                else:
                    is_available = translator.is_available()
                    if is_available:
                        QMessageBox.information(self, "测试成功", f"翻译器 {translator_type} 可用")
                    else:
                        QMessageBox.warning(self, "测试失败", f"翻译器 {translator_type} 不可用")
            else:
                QMessageBox.critical(self, "错误", f"无法创建翻译器: {translator_type}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"测试翻译器失败: {e}")
    
    def save_original_subtitle(self):
        """保存原文字幕"""
        if not self.original_subtitles:
            QMessageBox.warning(self, "警告", "没有原文字幕可保存")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存原文字幕",
            "original_subtitles.srt",
            "SRT文件 (*.srt);;所有文件 (*)"
        )
        
        if file_path:
            try:
                success = self.subtitle_manager.save_srt(self.original_subtitles, file_path)
                if success:
                    QMessageBox.information(self, "成功", "原文字幕保存成功")
                else:
                    QMessageBox.critical(self, "错误", "原文字幕保存失败")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"保存失败: {e}")
    
    def save_translated_subtitle(self):
        """保存翻译字幕"""
        if not self.translated_subtitles:
            QMessageBox.warning(self, "警告", "没有翻译字幕可保存")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存翻译字幕",
            "translated_subtitles.srt",
            "SRT文件 (*.srt);;所有文件 (*)"
        )
        
        if file_path:
            try:
                success = self.subtitle_manager.save_srt(self.translated_subtitles, file_path)
                if success:
                    QMessageBox.information(self, "成功", "翻译字幕保存成功")
                else:
                    QMessageBox.critical(self, "错误", "翻译字幕保存失败")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"保存失败: {e}")
    
    def save_both_subtitles(self):
        """保存双语字幕"""
        if not self.original_subtitles or not self.translated_subtitles:
            QMessageBox.warning(self, "警告", "需要同时有原文和翻译字幕")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存双语字幕",
            "bilingual_subtitles.srt",
            "SRT文件 (*.srt);;所有文件 (*)"
        )
        
        if file_path:
            try:
                # 合并字幕
                merged_subtitles = self.subtitle_manager.merge_subtitles(
                    self.original_subtitles, 
                    self.translated_subtitles
                )
                
                success = self.subtitle_manager.save_srt(merged_subtitles, file_path)
                if success:
                    QMessageBox.information(self, "成功", "双语字幕保存成功")
                else:
                    QMessageBox.critical(self, "错误", "双语字幕保存失败")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"保存失败: {e}")
    
    def open_config_dialog(self):
        """打开配置对话框"""
        try:
            dialog = ConfigDialog(config, self)
            if dialog.exec_() == ConfigDialog.Accepted:
                # 配置已更新，可以在这里添加刷新逻辑
                self.status_label.setText("配置已更新")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"打开配置对话框失败: {e}")
    
    def on_error(self, error_message):
        """错误处理"""
        QMessageBox.critical(self, "错误", error_message)
        self.process_button.setEnabled(True)
        self.browse_button.setEnabled(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("发生错误")

def main():
    app = QApplication(sys.argv)
    window = SimpleMainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()