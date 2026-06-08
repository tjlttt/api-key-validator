# AI API Key Validator

一个功能完善的 AI API Key 验证工具，支持多种主流 AI 服务提供商。

## 功能特性

- 支持 13+ 主流 AI 服务提供商
- **自动识别 API Key 提供商**（新增）
- 现代化的图形界面
- 异步验证，响应快速
- 批量验证功能
- 结果导出（JSON/CSV）
- 本地保存 API Key

## 自动识别功能

工具可以根据 API Key 的格式特征自动识别提供商：

| Key 前缀/格式 | 识别的提供商 |
|--------------|-------------|
| `sk-ant-` | Anthropic |
| `hf_` | Hugging Face |
| `r8_` | Replicate |
| `AI` + 39-40字符 | Google AI |
| `sk-proj-` / `sk-svcacct-` | OpenAI (项目Key) |
| `sk-` + 其他长度 | OpenAI/DeepSeek/Moonshot/通义千问 |
| 包含 `.` 的长字符串 | 智谱AI |

## 支持的提供商

| 提供商 | 支持的模型 |
|--------|-----------|
| OpenAI | GPT-4o, GPT-4-turbo, GPT-4, GPT-3.5-turbo, GPT-4o-mini |
| Anthropic | Claude-3.5-Sonnet, Claude-3.5-Haiku, Claude-3-Opus |
| Google AI | Gemini-1.5-Pro, Gemini-1.5-Flash, Gemini-Pro |
| Azure OpenAI | GPT-4, GPT-35-turbo |
| Hugging Face | Llama-2, Mixtral 等 |
| Cohere | Command-R-Plus, Command-R, Command |
| Replicate | Llama-2, Mixtral 等 |
| DeepSeek | DeepSeek-Chat, DeepSeek-Coder |
| Moonshot | Moonshot-v1-8k, Moonshot-v1-32k, Moonshot-v1-128k |
| 智谱AI | GLM-4, GLM-4-Air, GLM-3-Turbo |
| 通义千问 | Qwen-Turbo, Qwen-Plus, Qwen-Max |
| 文心一言 | ERNIE-Bot-4, ERNIE-Bot, ERNIE-Bot-turbo |
| 讯飞星火 | Spark3.5, Spark3.0, Spark2.0 |

## 安装

1. 克隆或下载项目

2. 安装依赖：
```bash
pip install -r requirements.txt
```

## 使用方法

### 启动程序

```bash
python main.py
```

### 自动识别验证（推荐）

1. 输入 API Key（无需选择提供商）
2. 点击"自动识别并验证"按钮
3. 工具会自动检测 Key 格式并验证

### 单个验证（手动选择）

1. 从下拉菜单选择 AI 提供商
2. 输入 API Key（某些提供商需要额外参数）
3. 点击"验证 API Key"按钮

### 批量验证

1. 先保存各个提供商的 Key
2. 点击"批量验证所有 Key"

### 导出结果

- 点击"导出为 JSON"导出完整结果
- 点击"导出为 CSV"导出表格格式

## 注意事项

- API Key 以密文形式显示，保护隐私
- 验证结果保存在本地，不上传任何数据
- 某些提供商可能需要额外参数：
  - Azure OpenAI：需要 Endpoint
  - 文心一言：需要 Secret Key
  - 讯飞星火：需要 API Secret 和 App ID

## 系统要求

- Python 3.8+
- Windows/macOS/Linux

## 许可证

MIT License
