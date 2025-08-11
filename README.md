# 字幕提取翻译工具

一个基于Python和PyQt5的视频字幕提取和翻译工具，集成了Whisper语音识别和多种翻译服务。

## 功能特性

- 🎵 **音频提取**: 支持多种视频格式，使用FFmpeg进行高质量音频提取
- 🎯 **字幕提取**: 基于OpenAI Whisper模型，支持多种质量模式和语言
- 🌐 **多翻译器**: 支持Ollama、OpenAI、Google翻译等多种翻译服务
- 📝 **字幕管理**: SRT格式字幕的导入、导出和编辑功能
- 🖥️ **双界面**: 提供完整版和简化版两种用户界面

## 系统要求

- Python 3.8+
- FFmpeg
- 足够的磁盘空间用于模型存储

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装FFmpeg

请从 [FFmpeg官网](https://ffmpeg.org/download.html) 下载并安装FFmpeg，确保其在系统PATH中。

### 3. 配置设置

编辑 `config.json` 文件，配置翻译服务的API密钥等信息。

### 4. 运行程序

```bash
# 启动完整版界面
python main.py

# 启动简化版界面
python main.py --simple

# 检查系统环境
python main.py --check
```

## 使用指南

### 基本工作流程

1. **选择文件** - 点击"浏览文件"选择视频或音频文件
2. **设置参数** - 选择源语言、质量模式、翻译器和目标语言
3. **开始处理** - 点击"一键处理"或分步执行
4. **预览结果** - 查看提取和翻译的字幕
5. **导出字幕** - 保存为SRT格式文件

### 质量模式说明

- **极速模式**: 使用tiny模型，处理速度最快
- **平衡模式**: 使用base模型，速度和质量平衡
- **高质量模式**: 使用small模型，较好的识别质量
- **最佳质量模式**: 使用medium模型，最佳识别质量

### 翻译器配置

#### Ollama翻译器
```json
{
  "translator": {
    "ollama": {
      "base_url": "http://localhost:11434",
      "model": "gemma3:12b",
      "fast_model": "qwen3:8b"
    }
  }
}
```

#### OpenAI翻译器
```json
{
  "translator": {
    "openai": {
      "api_key": "your-api-key",
      "model": "gpt-3.5-turbo",
      "base_url": "https://api.openai.com/v1"
    }
  }
}
```

#### Google翻译器
```json
{
  "translator": {
    "google": {
      "api_key": "your-api-key",
      "project_id": "your-project-id"
    }
  }
}
```

## 项目结构

```
translateV4/
├── main.py                 # 主程序入口
├── config.json            # 配置文件
├── requirements.txt       # 依赖包列表
├── README.md              # 项目文档
├── core/                  # 核心功能模块
│   ├── __init__.py
│   ├── audio_extractor.py      # 音频提取
│   ├── subtitle_extractor.py   # 字幕提取
│   ├── base_translator.py      # 翻译器基类
│   ├── ollama_translator.py    # Ollama翻译器
│   ├── openai_translator.py    # OpenAI翻译器
│   ├── google_translator.py    # Google翻译器
│   ├── translator_factory.py   # 翻译器工厂
│   └── subtitle_manager.py     # 字幕管理
├── ui/                    # 用户界面
│   ├── __init__.py
│   ├── main_window.py          # 完整版界面
│   └── main_window_simple.py   # 简化版界面
└── utils/                 # 工具模块
    ├── __init__.py
    └── config.py              # 配置管理
```

## 故障排除

### 常见问题

1. **FFmpeg未找到**
   - 确保FFmpeg已安装并在PATH中
   - Windows用户可以下载便携版并添加到环境变量

2. **模型下载失败**
   - 检查网络连接
   - 可以手动下载Whisper模型到缓存目录

3. **翻译服务连接失败**
   - 检查API配置和网络连接
   - 验证API密钥是否正确

4. **内存不足**
   - 使用较小的Whisper模型（tiny或base）
   - 增加系统内存或使用虚拟内存

### 环境检查

运行以下命令检查系统环境：

```bash
python main.py --check
```

## 开发指南

### 添加新翻译器

1. 继承 `BaseTranslator` 类
2. 实现必要的翻译方法
3. 在 `TranslatorFactory` 中注册
4. 更新配置文件

### 自定义界面

- 基于PyQt5的模块化设计
- 支持主题定制
- 响应式布局

## 许可证

本项目采用MIT许可证。详见LICENSE文件。

## 贡献

欢迎提交Issue和Pull Request来改进这个项目。

## 更新日志

### v1.0.0
- 基础字幕提取和翻译功能
- 多翻译器支持
- 图形用户界面
- 配置管理系统