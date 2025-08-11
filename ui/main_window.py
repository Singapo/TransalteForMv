import sys
import os
import threading
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                            QWidget, QPushButton, QLabel, QLineEdit, QTextEdit, 
                            QComboBox, QProgressBar, QFileDialog, QMessageBox,
                            QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView,
                            QSplitter, QGroupBox, QCheckBox, QSpinBox, QDoubleSpinBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QIcon

from core.audio_extractor import AudioExtractor
from core.subtitle_extractor import SubtitleExtractor
from core.subtitle_manager import SubtitleManager
from core.translator_factory import TranslatorManager
from utils.config import config
from ui.config_dialog import ConfigDialog

class WorkerThread(QThread):
    """工作线程，用于执行耗时操作"""
    progress_updated = pyqtSignal(int)
    status_updated = pyqtSignal(str)
    finished = pyqtSignal(object)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, task_type, **kwargs):
        super().__init__()
        self.task_type = task_type
        self.kwargs = kwargs
        self.result = None
    
    def run(self):
        try:
            if self.task_type == "extract_audio":
                self._extract_audio()
            elif self.task_type == "extract_subtitle":
                self._extract_subtitle()
            elif self.task_type == "translate_subtitle":
                self._translate_subtitle()
        except Exception as e:
            self.error_occurred.emit(str(e))
    
    def _extract_audio(self):
        extractor = AudioExtractor()
        video_path = self.kwargs['video_path']
        audio_path = self.kwargs['audio_path']
        
        self.status_updated.emit("正在提取音频...")
        self.progress_updated.emit(25)
        
        success = extractor.extract_audio(video_path, audio_path)
        
        self.progress_updated.emit(100)
        self.finished.emit({"success": success, "audio_path": audio_path})
    
    def _extract_subtitle(self):
        extractor = SubtitleExtractor(config)
        audio_path = self.kwargs['audio_path']
        language = self.kwargs['language']
        quality_mode = self.kwargs['quality_mode']
        
        self.status_updated.emit("正在加载Whisper模型...")
        self.progress_updated.emit(10)
        
        self.status_updated.emit("正在提取字幕...")
        self.progress_updated.emit(30)
        
        subtitles = extractor.extract_subtitle_with_quality_options(
            audio_path, language, quality_mode
        )
        
        self.progress_updated.emit(100)
        self.finished.emit({"subtitles": subtitles})
    
    def _translate_subtitle(self):
        translator_manager = TranslatorManager(config.translator_config)
        subtitles = self.kwargs['subtitles']
        target_language = self.kwargs['target_language']
        translator_type = self.kwargs['translator_type']
        
        self.status_updated.emit("正在翻译字幕...")
        self.progress_updated.emit(10)
        
        translator = translator_manager.get_translator(translator_type)
        if not translator:
            raise Exception(f"无法创建翻译器: {translator_type}")
        
        # 定义进度回调，将核心进度映射到UI
        def progress_callback(current, total, status):
            try:
                percent = int((current / total) * 100) if total else 0
                self.status_updated.emit(status)
                self.progress_updated.emit(min(max(percent, 0), 99))
            except Exception:
                pass
        
        translated_subtitles = translator.translate_subtitles(
            subtitles, target_language, progress_callback=progress_callback
        )
        
        self.progress_updated.emit(100)
        self.finished.emit({"translated_subtitles": translated_subtitles})

class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.subtitles = []
        self.translated_subtitles = []
        self.current_file_path = ""
        self.audio_path = ""
        
        # 初始化组件
        self.subtitle_manager = SubtitleManager()
        self.translator_manager = TranslatorManager(config.translator_config)
        
        self.init_ui()
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("字幕提取翻译工具 v1.0")
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建选项卡
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)
        
        # 创建各个选项卡
        self.create_file_tab()
        self.create_subtitle_tab()
        self.create_translate_tab()
        self.create_settings_tab()
        
        # 创建状态栏
        self.create_status_bar()
        
        # 设置信号连接
        self.setup_connections()
    
    def create_file_tab(self):
        """创建文件处理选项卡"""
        file_widget = QWidget()
        layout = QVBoxLayout(file_widget)
        
        # 文件选择组
        file_group = QGroupBox("文件选择")
        file_layout = QVBoxLayout(file_group)
        
        # 文件路径输入
        path_layout = QHBoxLayout()
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setPlaceholderText("选择视频或音频文件...")
        self.browse_button = QPushButton("浏览")
        path_layout.addWidget(QLabel("文件路径:"))
        path_layout.addWidget(self.file_path_edit)
        path_layout.addWidget(self.browse_button)
        file_layout.addLayout(path_layout)
        
        layout.addWidget(file_group)
        
        # 提取设置组
        extract_group = QGroupBox("提取设置")
        extract_layout = QVBoxLayout(extract_group)
        
        # 语言选择
        lang_layout = QHBoxLayout()
        self.language_combo = QComboBox()
        # 修正：使用 addItem(label, userData) 而不是传入元组
        self.language_combo.addItem("日语", "ja")
        self.language_combo.addItem("英语", "en")
        self.language_combo.addItem("中文", "zh")
        self.language_combo.addItem("韩语", "ko")
        self.language_combo.addItem("自动检测", "auto")
        lang_layout.addWidget(QLabel("源语言:"))
        lang_layout.addWidget(self.language_combo)
        lang_layout.addStretch()
        extract_layout.addLayout(lang_layout)
        
        # 质量模式选择
        quality_layout = QHBoxLayout()
        self.quality_combo = QComboBox()
        # 修正：使用 addItem(label, userData) 而不是传入元组
        self.quality_combo.addItem("极速模式", "fast")
        self.quality_combo.addItem("平衡模式", "balanced")
        self.quality_combo.addItem("高质量模式", "good")
        self.quality_combo.addItem("最佳质量模式", "best")
        self.quality_combo.setCurrentIndex(1)  # 默认平衡模式
        quality_layout.addWidget(QLabel("质量模式:"))
        quality_layout.addWidget(self.quality_combo)
        quality_layout.addStretch()
        extract_layout.addLayout(quality_layout)
        
        layout.addWidget(extract_group)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        self.extract_button = QPushButton("提取字幕")
        self.extract_button.setEnabled(False)
        button_layout.addWidget(self.extract_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # 进度条和状态
        self.progress_bar = QProgressBar()
        self.status_label = QLabel("就绪")
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.status_label)
        
        layout.addStretch()
        self.tab_widget.addTab(file_widget, "文件处理")
    
    def create_subtitle_tab(self):
        """创建字幕预览选项卡"""
        subtitle_widget = QWidget()
        layout = QVBoxLayout(subtitle_widget)
        
        # 字幕表格
        self.subtitle_table = QTableWidget()
        self.subtitle_table.setColumnCount(4)
        self.subtitle_table.setHorizontalHeaderLabels(["开始时间", "结束时间", "原文", "翻译"])
        
        # 设置表格属性
        header = self.subtitle_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        
        layout.addWidget(self.subtitle_table)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        self.load_srt_button = QPushButton("加载SRT文件")
        self.save_srt_button = QPushButton("保存SRT文件")
        self.save_srt_button.setEnabled(False)
        button_layout.addWidget(self.load_srt_button)
        button_layout.addWidget(self.save_srt_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        self.tab_widget.addTab(subtitle_widget, "字幕预览")
    
    def create_translate_tab(self):
        """创建翻译选项卡"""
        translate_widget = QWidget()
        layout = QVBoxLayout(translate_widget)
        
        # 翻译设置组
        translate_group = QGroupBox("翻译设置")
        translate_layout = QVBoxLayout(translate_group)
        
        # 翻译器选择
        translator_layout = QHBoxLayout()
        self.translator_combo = QComboBox()
        # 修正：使用 addItem(label, userData) 而不是传入元组
        self.translator_combo.addItem("Ollama翻译", "ollama")
        self.translator_combo.addItem("增强版Ollama翻译", "enhanced_ollama")
        self.translator_combo.addItem("OpenAI翻译", "openai")
        self.translator_combo.addItem("Google翻译", "google")
        translator_layout.addWidget(QLabel("翻译器:"))
        translator_layout.addWidget(self.translator_combo)
        translator_layout.addStretch()
        translate_layout.addLayout(translator_layout)
        
        # 目标语言选择
        target_lang_layout = QHBoxLayout()
        self.target_language_combo = QComboBox()
        # 修正：使用 addItem(label, userData) 确保 currentData() 返回语言代码
        self.target_language_combo.addItem("中文", "zh")
        self.target_language_combo.addItem("英语", "en")
        self.target_language_combo.addItem("日语", "ja")
        self.target_language_combo.addItem("韩语", "ko")
        target_lang_layout.addWidget(QLabel("目标语言:"))
        target_lang_layout.addWidget(self.target_language_combo)
        target_lang_layout.addStretch()
        translate_layout.addLayout(target_lang_layout)
        
        layout.addWidget(translate_group)
        
        # 翻译按钮
        button_layout = QHBoxLayout()
        self.translate_button = QPushButton("翻译字幕")
        self.translate_button.setEnabled(False)
        self.test_translator_button = QPushButton("测试翻译器")
        button_layout.addWidget(self.translate_button)
        button_layout.addWidget(self.test_translator_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # 翻译状态
        self.translate_status_label = QLabel("未开始翻译")
        layout.addWidget(self.translate_status_label)
        
        layout.addStretch()
        self.tab_widget.addTab(translate_widget, "字幕翻译")
    
    def create_settings_tab(self):
        """创建设置选项卡"""
        settings_widget = QWidget()
        layout = QVBoxLayout(settings_widget)
        
        # Whisper设置组
        whisper_group = QGroupBox("Whisper设置")
        whisper_layout = QVBoxLayout(whisper_group)
        
        # 设备选择
        device_layout = QHBoxLayout()
        self.device_combo = QComboBox()
        self.device_combo.addItems(["cpu", "cuda", "auto"])
        device_layout.addWidget(QLabel("计算设备:"))
        device_layout.addWidget(self.device_combo)
        device_layout.addStretch()
        whisper_layout.addLayout(device_layout)
        
        # 句子分割设置
        self.enable_sentence_split = QCheckBox("启用智能句子分割")
        self.enable_sentence_split.setChecked(True)
        whisper_layout.addWidget(self.enable_sentence_split)

        # 逐词时间戳
        self.enable_word_timestamps = QCheckBox("逐词时间戳（更慢，精确到词）")
        self.enable_word_timestamps.setChecked(False)
        whisper_layout.addWidget(self.enable_word_timestamps)
        
        layout.addWidget(whisper_group)
        
        # 翻译器设置组
        translator_group = QGroupBox("翻译器设置")
        translator_layout = QVBoxLayout(translator_group)
        
        # 默认翻译器
        default_layout = QHBoxLayout()
        self.default_translator_combo = QComboBox()
        self.default_translator_combo.addItems(["ollama", "enhanced_ollama", "openai", "google"])
        default_layout.addWidget(QLabel("默认翻译器:"))
        default_layout.addWidget(self.default_translator_combo)
        default_layout.addStretch()
        translator_layout.addLayout(default_layout)
        
        layout.addWidget(translator_group)
        
        # 配置设置按钮
        self.config_button = QPushButton("配置设置")
        self.config_button.setToolTip("打开高级配置对话框，设置翻译器参数和提示词")
        layout.addWidget(self.config_button)
        
        # 保存设置按钮
        self.save_settings_button = QPushButton("保存设置")
        layout.addWidget(self.save_settings_button)
        
        layout.addStretch()
        self.tab_widget.addTab(settings_widget, "设置")
        
        # 从配置加载设置
        self.load_settings()
    
    def load_settings(self):
        """从配置文件加载设置"""
        try:
            # 加载 Whisper 设置
            whisper_config = config.get_whisper_config()
            
            # 设备设置
            device = whisper_config.get('device', 'auto')
            index = self.device_combo.findText(device)
            if index >= 0:
                self.device_combo.setCurrentIndex(index)
            
            # 句子分割设置
            self.enable_sentence_split.setChecked(
                whisper_config.get('enable_sentence_split', True)
            )
            
            # 逐词时间戳设置
            self.enable_word_timestamps.setChecked(
                whisper_config.get('word_timestamps', False)
            )
            
            # 加载翻译器设置
            translator_config = config.get('translator', {})
            default_translator = translator_config.get('default', 'ollama')
            index = self.default_translator_combo.findText(default_translator)
            if index >= 0:
                self.default_translator_combo.setCurrentIndex(index)
                
        except Exception as e:
            print(f"加载设置失败: {e}")
    
    def save_settings(self):
        """保存设置到配置文件"""
        try:
            # 保存 Whisper 设置
            whisper_config = {
                'device': self.device_combo.currentText(),
                'enable_sentence_split': self.enable_sentence_split.isChecked(),
                'word_timestamps': self.enable_word_timestamps.isChecked()
            }
            config.update_whisper_config(whisper_config)
            
            # 保存翻译器设置
            config.set('translator.default', self.default_translator_combo.currentText())
            
            # 保存到文件
            config.save()
            
            QMessageBox.information(self, "成功", "设置已保存")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存设置失败: {e}")

    def setup_connections(self):
        """设置信号连接"""
        # 文件处理相关
        self.browse_button.clicked.connect(self.browse_file)
        self.extract_button.clicked.connect(self.extract_subtitle)
        self.file_path_edit.textChanged.connect(self.on_file_path_changed)
        
        # 字幕相关
        self.load_srt_button.clicked.connect(self.load_srt_file)
        self.save_srt_button.clicked.connect(self.save_srt_file)
        
        # 翻译相关
        self.translate_button.clicked.connect(self.translate_subtitle)
        self.test_translator_button.clicked.connect(self.test_translator)
        
        # 设置相关
        self.save_settings_button.clicked.connect(self.save_settings)
        self.config_button.clicked.connect(self.open_config_dialog)
    
    def create_status_bar(self):
        """创建状态栏"""
        self.statusBar().showMessage("就绪")
    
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
        self.extract_button.setEnabled(has_file)
    
    def extract_subtitle(self):
        """提取字幕"""
        if not self.current_file_path:
            QMessageBox.warning(self, "警告", "请先选择文件")
            return
        
        # 准备音频文件路径
        base_name = os.path.splitext(os.path.basename(self.current_file_path))[0]
        self.audio_path = f"temp_{base_name}.wav"
        
        # 获取设置
        language = self.language_combo.currentData() or self.language_combo.currentText()
        quality_mode = self.quality_combo.currentData() or self.quality_combo.currentText()
        
        # 创建工作线程
        self.worker = WorkerThread(
            "extract_audio",
            video_path=self.current_file_path,
            audio_path=self.audio_path
        )
        
        self.worker.progress_updated.connect(self.progress_bar.setValue)
        self.worker.status_updated.connect(self.status_label.setText)
        self.worker.finished.connect(self.on_audio_extracted)
        self.worker.error_occurred.connect(self.on_error)
        
        self.extract_button.setEnabled(False)
        self.worker.start()
    
    def on_audio_extracted(self, result):
        """音频提取完成"""
        if result["success"]:
            # 开始提取字幕
            language = self.language_combo.currentData() or self.language_combo.currentText()
            quality_mode = self.quality_combo.currentData() or self.quality_combo.currentText()
            
            self.worker = WorkerThread(
                "extract_subtitle",
                audio_path=result["audio_path"],
                language=language,
                quality_mode=quality_mode
            )
            
            self.worker.progress_updated.connect(self.progress_bar.setValue)
            self.worker.status_updated.connect(self.status_label.setText)
            self.worker.finished.connect(self.on_subtitle_extracted)
            self.worker.error_occurred.connect(self.on_error)
            
            self.worker.start()
        else:
            QMessageBox.critical(self, "错误", "音频提取失败")
            self.extract_button.setEnabled(True)
    
    def on_subtitle_extracted(self, result):
        """字幕提取完成"""
        self.subtitles = result["subtitles"]
        self.update_subtitle_table()
        self.translate_button.setEnabled(True)
        self.save_srt_button.setEnabled(True)
        self.extract_button.setEnabled(True)
        
        self.status_label.setText(f"字幕提取完成，共 {len(self.subtitles)} 条")
        self.progress_bar.setValue(0)
        
        # 清理临时音频文件
        if os.path.exists(self.audio_path):
            try:
                os.remove(self.audio_path)
            except:
                pass
    
    def translate_subtitle(self):
        """翻译字幕"""
        if not self.subtitles:
            QMessageBox.warning(self, "警告", "请先提取字幕")
            return
        
        target_language = self.target_language_combo.currentData() or self.target_language_combo.currentText()
        translator_type = self.translator_combo.currentData() or self.translator_combo.currentText()
        
        # 创建工作线程
        self.worker = WorkerThread(
            "translate_subtitle",
            subtitles=self.subtitles,
            target_language=target_language,
            translator_type=translator_type
        )
        
        self.worker.progress_updated.connect(self.progress_bar.setValue)
        self.worker.status_updated.connect(self.translate_status_label.setText)
        self.worker.finished.connect(self.on_subtitle_translated)
        self.worker.error_occurred.connect(self.on_error)
        
        self.translate_button.setEnabled(False)
        self.worker.start()
    
    def on_subtitle_translated(self, result):
        """字幕翻译完成"""
        self.translated_subtitles = result["translated_subtitles"]
        self.update_subtitle_table()
        self.translate_button.setEnabled(True)
        
        self.translate_status_label.setText(f"翻译完成，共 {len(self.translated_subtitles)} 条")
        self.progress_bar.setValue(0)
    
    def update_subtitle_table(self):
        """更新字幕表格"""
        subtitles_to_show = self.translated_subtitles if self.translated_subtitles else self.subtitles
        
        self.subtitle_table.setRowCount(len(subtitles_to_show))
        
        for i, subtitle in enumerate(subtitles_to_show):
            # 开始时间
            start_time = self.subtitle_manager.format_time(subtitle['start'])
            self.subtitle_table.setItem(i, 0, QTableWidgetItem(start_time))
            
            # 结束时间
            end_time = self.subtitle_manager.format_time(subtitle['end'])
            self.subtitle_table.setItem(i, 1, QTableWidgetItem(end_time))
            
            # 原文
            original_text = subtitle.get('original_text', subtitle['text'])
            self.subtitle_table.setItem(i, 2, QTableWidgetItem(original_text))
            
            # 翻译
            translated_text = subtitle.get('text', '') if self.translated_subtitles else ''
            self.subtitle_table.setItem(i, 3, QTableWidgetItem(translated_text))
    
    def load_srt_file(self):
        """加载SRT文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "加载SRT字幕文件",
            "",
            "SRT文件 (*.srt);;所有文件 (*)"
        )
        
        if file_path:
            try:
                self.subtitles = self.subtitle_manager.load_srt(file_path)
                self.translated_subtitles = []
                self.update_subtitle_table()
                self.translate_button.setEnabled(True)
                self.save_srt_button.setEnabled(True)
                QMessageBox.information(self, "成功", f"成功加载 {len(self.subtitles)} 条字幕")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"加载SRT文件失败: {e}")
    
    def save_srt_file(self):
        """保存SRT文件"""
        subtitles_to_save = self.translated_subtitles if self.translated_subtitles else self.subtitles
        
        if not subtitles_to_save:
            QMessageBox.warning(self, "警告", "没有字幕可保存")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存SRT字幕文件",
            "",
            "SRT文件 (*.srt);;所有文件 (*)"
        )
        
        if file_path:
            try:
                success = self.subtitle_manager.save_srt(subtitles_to_save, file_path)
                if success:
                    QMessageBox.information(self, "成功", "字幕文件保存成功")
                else:
                    QMessageBox.critical(self, "错误", "字幕文件保存失败")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"保存SRT文件失败: {e}")
    
    def test_translator(self):
        """测试翻译器"""
        translator_type = self.translator_combo.currentData() or self.translator_combo.currentText()
        
        try:
            translator = self.translator_manager.get_translator(translator_type)
            if translator:
                if hasattr(translator, 'test_connection'):
                    result = translator.test_connection()
                    if result['status'] == 'success':
                        QMessageBox.information(self, "测试成功", f"翻译器 {translator_type} 连接正常")
                    else:
                        QMessageBox.warning(self, "测试失败", f"翻译器 {translator_type} 连接失败: {result['message']}")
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
    
    def open_config_dialog(self):
        """打开配置对话框"""
        try:
            dialog = ConfigDialog(config, self)
            if dialog.exec_() == ConfigDialog.Accepted:
                # 配置已保存，重新实例化翻译器管理器以应用新设置
                self.translator_manager = TranslatorManager(config.translator_config)
                self.statusBar().showMessage("配置已更新", 3000)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"打开配置对话框失败: {str(e)}")
    
    def on_error(self, error_message):
        """错误处理"""
        QMessageBox.critical(self, "错误", error_message)
        self.extract_button.setEnabled(True)
        self.translate_button.setEnabled(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("发生错误")

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()