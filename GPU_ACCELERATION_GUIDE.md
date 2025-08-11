# Ollama性能优化指南 - GPU加速解决方案

## 🎯 核心理念

**不延长超时时间，而是从根本上提升性能！**

## 🚀 GPU加速设置

### 1. **检查GPU状态**
```bash
# 检查NVIDIA GPU
nvidia-smi

# 检查Ollama是否识别GPU
ollama ps
```

### 2. **确保CUDA环境**
- 安装最新的NVIDIA驱动
- 安装CUDA Toolkit (推荐11.8+)
- 重启Ollama服务以启用GPU

### 3. **重启Ollama服务**
```bash
# Windows (管理员权限)
taskkill /f /im ollama.exe
ollama serve

# 或者重启Ollama服务
```

## ⚡ 性能优化策略

### 1. **智能模型选择**
```json
{
  "enable_fast_mode": true,    // ✅ 已启用
  "model": "gemma3:12b",       // 大模型，适合复杂翻译
  "fast_model": "qwen3:8b"     // 快速模型，适合短文本
}
```

**自动切换逻辑：**
- 短文本 (<100字符) → `qwen3:8b` (快速)
- 长文本 (≥100字符) → `gemma3:12b` (精确)
- 超时重试 → 自动切换到快速模型

### 2. **模型预加载**
```bash
# 预加载常用模型到内存
ollama run qwen3:8b
ollama run gemma3:12b
```

### 3. **系统资源优化**
- 关闭不必要的程序
- 确保足够的内存 (推荐16GB+)
- 使用SSD存储模型文件

## 🔧 故障排除

### 1. **GPU未被识别**
```bash
# 检查Ollama版本
ollama --version

# 重新安装Ollama (确保GPU版本)
# 下载最新版本并重新安装
```

### 2. **内存不足**
```bash
# 检查可用内存
wmic OS get TotalVisibleMemorySize,FreePhysicalMemory

# 如果内存不足，使用更小的模型
```

### 3. **CUDA错误**
- 更新NVIDIA驱动
- 重新安装CUDA Toolkit
- 检查环境变量设置

## 📊 性能监控

应用程序现在会提供详细的性能信息：

```
Ollama翻译超时 (尝试1/3)
当前超时设置: 30秒
💡 性能优化建议:
   1. 检查Ollama是否启用GPU加速
   2. 考虑使用更小的模型
   3. 启用快速模式处理短文本
```

## 🎛️ 推荐配置

### 高性能配置 (有GPU)
```json
{
  "model": "gemma3:12b",
  "fast_model": "qwen3:8b", 
  "enable_fast_mode": true,
  "timeout": 30
}
```

### 兼容性配置 (无GPU/低配置)
```json
{
  "model": "qwen3:8b",
  "fast_model": "qwen3:8b",
  "enable_fast_mode": true,
  "timeout": 30
}
```

## 🔍 GPU检测功能

应用程序现在包含GPU检测功能：
- 自动检查运行中的模型
- 提供GPU优化建议
- 监控系统性能状态

## 📈 预期性能提升

启用GPU加速后：
- **翻译速度提升**: 5-10倍
- **超时频率**: 显著降低
- **系统响应**: 更加流畅
- **资源利用**: 更加高效

## 💡 最佳实践

1. **预热模型**: 启动后先进行一次测试翻译
2. **批量处理**: 对多个短文本使用批量翻译
3. **监控资源**: 定期检查GPU和内存使用情况
4. **定期更新**: 保持Ollama和驱动程序最新

---

**记住：性能问题要从根本解决，而不是简单延长等待时间！**