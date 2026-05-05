<p align="center">
  <a href="#简体中文">简体中文</a> &nbsp;|&nbsp;
  <a href="#繁體中文">繁體中文</a> &nbsp;|&nbsp;
  <a href="#english">English</a>
</p>

---

# PersonaForge

<p align="center">
  <strong>基于 LLM 的个性化 AI 聊天分身训练与部署工具</strong><br/>
  <sub>v1.0.0 &nbsp;|&nbsp; Python 3.8+ &nbsp;|&nbsp; MIT License</sub>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License" />
  <img src="https://img.shields.io/badge/Dependencies-httpx_only-orange.svg" alt="Zero Dependencies" />
</p>

---

## 简体中文

### 🎉 项目介绍

**PersonaForge** 是一款面向开发者和 AI 爱好者的**个性化 AI 聊天分身训练与部署工具**。它的核心理念很简单：**用你的真实聊天记录，训练出一个"像你一样说话"的 AI 分身**。

#### 🎯 解决什么问题？

你是否曾想过——

- 想让 AI 助手用**你自己的语气和风格**来回复消息？
- 在社交平台上维护一个**风格一致的数字分身**？
- 保留亲人朋友的**对话记忆与表达风格**？
- 快速搭建一个**带有特定人格设定的聊天机器人**？

PersonaForge 正是为了解决这些需求而诞生的。它从你的真实聊天记录中提取语言风格、话题偏好和表达模式，然后通过智能 Prompt Engineering 技术，将这些特征注入到 LLM 中，最终生成一个高度还原你说话风格的 AI 分身。

#### 💡 灵感来源

这个项目的灵感来源于一个朴素的想法：**每个人的说话方式都是独一无二的**——有人喜欢用"哈哈"结尾，有人习惯用反问句，有人总是先发一个表情包再说话。这些细微的语言特征构成了我们独特的"对话人格"。PersonaForge 的目标就是捕捉并复现这些特征。

#### 🌟 自研差异化亮点

| 亮点 | 说明 |
|------|------|
| **零依赖核心** | 除 `httpx` 外全部使用 Python 标准库，无需 Docker 或复杂环境配置，`pip install` 即可运行 |
| **隐私优先** | 内置 13+ 条 PII（个人可识别信息）检测规则，支持严格模式，保护你的隐私数据安全 |
| **多 LLM 后端** | OpenAI / Anthropic Claude / Ollama 本地模型自由切换，不绑定任何单一服务商 |
| **Prompt Engineering 驱动** | 无需 GPU 训练，通过智能 prompt 生成实现人格复现，轻量高效 |
| **一键部署** | 内置 Web 聊天服务器和 Web 界面，无需额外前端开发 |
| **CLI 优先** | 所有操作通过命令行完成，完美融入开发者工作流 |

---

### ✨ 核心特性

- 📥 **多平台聊天记录导入** —— 支持微信、QQ、Telegram、WhatsApp 以及通用 JSON 格式，覆盖主流即时通讯平台
- 🔒 **智能隐私信息过滤** —— 内置 13+ 条正则检测规则，精准识别手机号、邮箱、身份证、银行卡、地址等敏感信息，支持自定义关键词和严格模式
- 🧠 **对话风格分析** —— 自动提取语气词使用频率、表达模式特征、话题偏好分布，构建完整的语言画像
- 🎭 **人格复现训练** —— 基于分析结果生成**人格 System Prompt** 和 **Few-shot 示例**，通过 Prompt Engineering 实现高保真风格复现
- 🔌 **多 LLM 后端支持** —— OpenAI GPT 系列、Anthropic Claude 系列、Ollama 本地模型，一个工具打通所有主流 LLM
- 📊 **人格相似度评估** —— 四维度评分体系：**风格一致性**、**回复质量**、**对话连贯性**、**人格相似度**，量化分身质量
- 🌐 **一键 Web 部署** —— 内置 HTTP 聊天服务器 + Web 界面，启动即用，无需额外前端框架
- 💬 **本地交互式对话** —— 终端内直接与分身对话，快速测试和调优
- 💾 **SQLite 数据持久化** —— 所有数据本地存储，安全可控，支持导出为 JSON / Markdown

---

### 🚀 快速开始

#### 📋 环境要求

- **Python** 3.8 或更高版本
- **pip** 包管理器
- （可选）OpenAI / Anthropic API 密钥，或本地安装 Ollama

#### 📦 安装步骤

```bash
# 克隆项目
git clone https://github.com/gitstq/PersonaForge.git
cd PersonaForge

# 安装依赖（仅需 httpx 一个外部依赖）
pip install -r requirements.txt

# 以开发模式安装 CLI 工具
pip install -e .
```

#### ⚡ 五分钟上手

```bash
# 1️⃣ 初始化项目配置
personaforge init

# 2️⃣ 编辑配置文件，填入你的 API 密钥
#    配置文件位于 ~/.personaforge/config.yaml
#    可参考项目根目录下的 config.example.yaml

# 3️⃣ 导入聊天记录（以 JSON 格式为例）
personaforge import --source json --file my_chats.json

# 4️⃣ 过滤隐私信息（建议开启严格模式）
personaforge filter --strict

# 5️⃣ 训练你的 AI 分身
personaforge train --backend openai --model gpt-3.5-turbo

# 6️⃣ 评估分身质量
personaforge evaluate

# 7️⃣ 在终端中与分身对话
personaforge chat

# 8️⃣ 一键部署到 Web
personaforge deploy --platform web
```

部署成功后，打开浏览器访问 `http://localhost:8080` 即可与你的 AI 分身聊天！

---

### 📖 详细使用指南

#### `personaforge init` —— 初始化项目

创建默认配置文件和项目目录结构。

```bash
personaforge init
```

初始化后会在 `~/.personaforge/` 目录下生成：
- `config.yaml` —— 主配置文件
- `personaforge.db` —— SQLite 数据库（首次使用其他命令时自动创建）

#### `personaforge import` —— 导入聊天记录

从不同平台导入聊天记录并存储到本地数据库。

```bash
# 从微信导入
personaforge import --source wechat --file wechat_export.json

# 从 Telegram 导出文件导入
personaforge import --source telegram --file telegram_result.json

# 从 QQ 导入
personaforge import --source qq --file qq_messages.json

# 从 WhatsApp 导入
personaforge import --source whatsapp --file whatsapp_chat.json

# 从通用 JSON 格式导入
personaforge import --source json --file my_chats.json
```

**通用 JSON 格式示例：**

```json
[
  {"role": "user", "content": "你好呀！"},
  {"role": "assistant", "content": "嗨～好久不见！最近怎么样？"}
]
```

#### `personaforge filter` —— 隐私信息过滤

对已导入的聊天记录执行隐私信息检测与脱敏处理。

```bash
# 标准模式（替换为占位符）
personaforge filter

# 严格模式（直接删除包含敏感信息的消息）
personaforge filter --strict
```

**内置检测规则包括：**
- 📱 手机号码（中国大陆 11 位 / 国际格式）
- 📧 电子邮箱地址
- 🪪 身份证号码（18 位）
- 💳 银行卡号（16-19 位）
- 🏠 详细地址信息
- 以及更多自定义规则...

#### `personaforge train` —— 训练分身

分析聊天记录并生成人格 Prompt，完成分身训练。

```bash
# 使用 OpenAI 后端训练
personaforge train --backend openai --model gpt-3.5-turbo

# 使用 Anthropic Claude 后端训练
personaforge train --backend anthropic --model claude-3-haiku-20240307

# 使用 Ollama 本地模型训练
personaforge train --backend ollama --model qwen2.5:7b
```

训练过程会自动完成：
1. 对话风格分析（语气词、表达模式、话题偏好）
2. 生成人格 System Prompt
3. 提取 Few-shot 对话示例
4. 将训练结果持久化到数据库

#### `personaforge evaluate` —— 评估分身质量

对已训练的分身进行多维度质量评估。

```bash
personaforge evaluate
```

**评估维度：**

| 维度 | 说明 |
|------|------|
| 🎨 风格一致性 | 分身回复与原始对话风格的一致程度 |
| 💎 回复质量 | 回复的合理性、丰富度和自然度 |
| 🔗 对话连贯性 | 多轮对话中的上下文衔接能力 |
| 🪞 人格相似度 | 综合评估分身与"真实你"的相似程度 |

#### `personaforge deploy` —— 部署分身

将训练好的分身部署为可访问的服务。

```bash
# 部署为 Web 聊天服务
personaforge deploy --platform web
```

部署后可通过浏览器访问内置 Web 聊天界面，默认地址为 `http://0.0.0.0:8080`。可在配置文件中自定义 `host` 和 `port`。

#### `personaforge chat` —— 本地交互式对话

在终端中直接与分身进行对话，适合快速测试和调优。

```bash
personaforge chat
```

进入交互模式后，直接输入消息即可对话，输入 `exit` 或按 `Ctrl+C` 退出。

#### `personaforge list` —— 列出已训练的分身

查看所有已训练的分身及其状态信息。

```bash
personaforge list
```

#### `personaforge export` —— 导出分身数据

将分身数据导出为不同格式。

```bash
# 导出为 JSON 格式
personaforge export --format json

# 导出为 Markdown 格式
personaforge export --format markdown
```

---

### ⚙️ 配置文件说明

配置文件位于 `~/.personaforge/config.yaml`，可参考项目根目录下的 `config.example.yaml`。

```yaml
# LLM 后端配置
llm:
  openai:
    api_key: "your-api-key"          # OpenAI API 密钥
    base_url: "https://api.openai.com/v1"  # API 地址（支持自定义代理）
    model: "gpt-3.5-turbo"           # 默认模型
  anthropic:
    api_key: "your-api-key"          # Anthropic API 密钥
    model: "claude-3-haiku-20240307" # 默认模型
  ollama:
    base_url: "http://localhost:11434"  # Ollama 服务地址
    model: "qwen2.5:7b"             # 默认模型

# 训练参数
training:
  default_backend: "openai"         # 默认 LLM 后端
  max_few_shot_examples: 20         # Few-shot 示例最大数量
  temperature: 0.8                  # 生成温度

# 隐私过滤配置
privacy:
  strict_mode: false                # 严格模式开关
  custom_keywords: []               # 自定义敏感关键词

# 部署配置
deploy:
  web:
    host: "0.0.0.0"                # Web 服务监听地址
    port: 8080                      # Web 服务端口
```

> 💡 **提示：** 如果你在国内使用 OpenAI API，可以在 `base_url` 中配置代理地址。

---

### 💡 设计思路与迭代规划

#### 🏗️ 设计理念

PersonaForge 的设计遵循以下核心原则：

1. **简单至上** —— 不引入不必要的复杂性。能用标准库解决的绝不引入第三方依赖，能用 CLI 完成的绝不要求 GUI。
2. **隐私为本** —— 聊天记录是最私密的个人数据。所有数据本地存储，内置多层隐私保护机制。
3. **开放灵活** —— 不绑定任何 LLM 服务商，支持云端 API 和本地模型，用户拥有完全的选择权。
4. **Prompt Engineering 驱动** —— 相比于需要大量算力的微调方案，PersonaForge 选择通过精心设计的 Prompt 来实现人格复现。这种方式更轻量、更快速、更易于迭代。

#### 🔧 技术选型原因

| 技术 | 选择原因 |
|------|----------|
| **Python 标准库** | 零额外依赖，跨平台兼容性好，CLI 和脚本生态成熟 |
| **httpx** | 唯一的外部依赖，支持异步 HTTP 调用，同时兼容 OpenAI 和 Anthropic API |
| **SQLite** | 嵌入式数据库，无需安装和配置，适合单机场景下的数据持久化 |
| **内置 HTTP 服务器** | 基于 `http.server` 标准库实现，无需 Nginx/Express 等额外组件 |

#### 🗺️ 后续迭代计划

- [ ] 🔌 **更多平台适配** —— 支持 Discord、Slack、Line 等更多聊天平台
- [ ] 🧪 **A/B 测试框架** —— 对比不同 Prompt 策略的分身效果
- [ ] 📱 **移动端适配** —— Web 界面响应式优化，支持手机访问
- [ ] 🔄 **持续学习** —— 基于新对话持续优化分身表现
- [ ] 🌍 **多语言人格** —— 支持中英混合等多语言对话风格
- [ ] 📊 **可视化分析面板** —— 对话风格分析结果的可视化展示
- [ ] 🔐 **端到端加密** —— 聊天记录导入和存储的加密保护

---

### 📦 打包与部署指南

#### 从源码安装

```bash
git clone https://github.com/gitstq/PersonaForge.git
cd PersonaForge
pip install -r requirements.txt
pip install -e .
```

#### 使用 pip 直接安装

```bash
pip install personaforge
```

#### Docker 部署（可选）

```bash
# 构建镜像
docker build -t personaforge .

# 运行容器
docker run -it -p 8080:8080 -v ~/.personaforge:/root/.personaforge personaforge
```

#### 生产环境部署建议

- 使用 **Gunicorn** 或 **uvicorn** 替代内置 HTTP 服务器以获得更好的并发性能
- 配置 **Nginx** 反向代理实现 HTTPS 和负载均衡
- 使用 **systemd** 或 **supervisor** 管理进程，确保服务自动重启

---

### 🤝 贡献指南

我们欢迎并感谢所有形式的贡献！无论是提交 Bug 报告、改进文档、还是提交代码 PR。

#### 🐛 提交 Bug

如果你发现了 Bug，请通过 [GitHub Issues](https://github.com/gitstq/PersonaForge/issues) 提交，并附上：

- 问题描述和复现步骤
- 运行环境信息（Python 版本、操作系统等）
- 相关的错误日志

#### 🔀 提交代码

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature-name`
3. 提交更改：`git commit -m "feat: add your feature description"`
4. 推送分支：`git push origin feature/your-feature-name`
5. 提交 Pull Request

#### 📝 代码规范

- 遵循 PEP 8 编码规范
- 为新功能编写单元测试
- 保持 CLI 接口向后兼容
- 提交信息遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范

---

### 📄 开源协议

本项目基于 [MIT License](https://opensource.org/licenses/MIT) 开源。

```
MIT License

Copyright (c) 2024 gitstq

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

你可以自由使用、修改和分发本项目，但请保留原始版权声明和许可声明。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---
---

## 繁體中文

<p align="center">
  <a href="#简体中文">简体中文</a> &nbsp;|&nbsp;
  <a href="#繁體中文">繁體中文</a> &nbsp;|&nbsp;
  <a href="#english">English</a>
</p>

---

# PersonaForge

<p align="center">
  <strong>基於 LLM 的個人化 AI 聊天分身訓練與部署工具</strong><br/>
  <sub>v1.0.0 &nbsp;|&nbsp; Python 3.8+ &nbsp;|&nbsp; MIT License</sub>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License" />
  <img src="https://img.shields.io/badge/Dependencies-httpx_only-orange.svg" alt="Zero Dependencies" />
</p>

---

### 🎉 專案介紹

**PersonaForge** 是一款面向開發者與 AI 愛好者的**個人化 AI 聊天分身訓練與部署工具**。它的核心理念很簡單：**用你的真實聊天記錄，訓練出一個「像你一樣說話」的 AI 分身**。

#### 🎯 解決什麼問題？

你是否曾想過——

- 想讓 AI 助手用**你自己的語氣和風格**來回覆訊息？
- 在社交平台上維護一個**風格一致的數位分身**？
- 保留親人朋友的**對話記憶與表達風格**？
- 快速搭建一個**帶有特定人格設定的聊天機器人**？

PersonaForge 正是為了解決這些需求而誕生的。它從你的真實聊天記錄中提取語言風格、話題偏好和表達模式，然後透過智慧 Prompt Engineering 技術，將這些特徵注入到 LLM 中，最終生成一個高度還原你說話風格的 AI 分身。

#### 💡 靈感來源

這個專案的靈感來源於一個樸素的想法：**每個人的說話方式都是獨一無二的**——有人喜歡用「哈哈」結尾，有人習慣用反問句，有人總是先發一個表情包再說話。這些細微的語言特徵構成了我們獨特的「對話人格」。PersonaForge 的目標就是捕捉並復現這些特徵。

#### 🌟 自研差異化亮點

| 亮點 | 說明 |
|------|------|
| **零依賴核心** | 除 `httpx` 外全部使用 Python 標準庫，無需 Docker 或複雜環境配置，`pip install` 即可運行 |
| **隱私優先** | 內建 13+ 條 PII（個人可識別資訊）偵測規則，支援嚴格模式，保護你的隱私資料安全 |
| **多 LLM 後端** | OpenAI / Anthropic Claude / Ollama 本地模型自由切換，不綁定任何單一服務商 |
| **Prompt Engineering 驅動** | 無需 GPU 訓練，透過智慧 prompt 生成實現人格復現，輕量高效 |
| **一鍵部署** | 內建 Web 聊天伺服器和 Web 介面，無需額外前端開發 |
| **CLI 優先** | 所有操作透過命令列完成，完美融入開發者工作流 |

---

### ✨ 核心特性

- 📥 **多平台聊天記錄匯入** —— 支援微信、QQ、Telegram、WhatsApp 以及通用 JSON 格式，涵蓋主流即時通訊平台
- 🔒 **智慧隱私資訊過濾** —— 內建 13+ 條正則偵測規則，精準識別手機號、電子信箱、身分證、銀行卡、地址等敏感資訊，支援自訂關鍵字和嚴格模式
- 🧠 **對話風格分析** —— 自動提取語氣詞使用頻率、表達模式特徵、話題偏好分佈，建構完整的語言畫像
- 🎭 **人格復現訓練** —— 基於分析結果生成**人格 System Prompt** 和 **Few-shot 範例**，透過 Prompt Engineering 實現高保真風格復現
- 🔌 **多 LLM 後端支援** —— OpenAI GPT 系列、Anthropic Claude 系列、Ollama 本地模型，一個工具打通所有主流 LLM
- 📊 **人格相似度評估** —— 四維度評分體系：**風格一致性**、**回覆品質**、**對話連貫性**、**人格相似度**，量化分身品質
- 🌐 **一鍵 Web 部署** —— 內建 HTTP 聊天伺服器 + Web 介面，啟動即用，無需額外前端框架
- 💬 **本地互動式對話** —— 終端內直接與分身對話，快速測試和調優
- 💾 **SQLite 資料持久化** —— 所有資料本地儲存，安全可控，支援匯出為 JSON / Markdown

---

### 🚀 快速開始

#### 📋 環境要求

- **Python** 3.8 或更高版本
- **pip** 套件管理器
- （可選）OpenAI / Anthropic API 金鑰，或本地安裝 Ollama

#### 📦 安裝步驟

```bash
# 克隆專案
git clone https://github.com/gitstq/PersonaForge.git
cd PersonaForge

# 安裝依賴（僅需 httpx 一個外部依賴）
pip install -r requirements.txt

# 以開發模式安裝 CLI 工具
pip install -e .
```

#### ⚡ 五分鐘上手

```bash
# 1️⃣ 初始化專案配置
personaforge init

# 2️⃣ 編輯配置檔，填入你的 API 金鑰
#    配置檔位於 ~/.personaforge/config.yaml
#    可參考專案根目錄下的 config.example.yaml

# 3️⃣ 匯入聊天記錄（以 JSON 格式為例）
personaforge import --source json --file my_chats.json

# 4️⃣ 過濾隱私資訊（建議開啟嚴格模式）
personaforge filter --strict

# 5️⃣ 訓練你的 AI 分身
personaforge train --backend openai --model gpt-3.5-turbo

# 6️⃣ 評估分身品質
personaforge evaluate

# 7️⃣ 在終端中與分身對話
personaforge chat

# 8️⃣ 一鍵部署到 Web
personaforge deploy --platform web
```

部署成功後，開啟瀏覽器造訪 `http://localhost:8080` 即可與你的 AI 分身聊天！

---

### 📖 詳細使用指南

#### `personaforge init` —— 初始化專案

建立預設配置檔和專案目錄結構。

```bash
personaforge init
```

初始化後會在 `~/.personaforge/` 目錄下生成：
- `config.yaml` —— 主配置檔
- `personaforge.db` —— SQLite 資料庫（首次使用其他命令時自動建立）

#### `personaforge import` —— 匯入聊天記錄

從不同平台匯入聊天記錄並儲存到本地資料庫。

```bash
# 從微信匯入
personaforge import --source wechat --file wechat_export.json

# 從 Telegram 匯出檔案匯入
personaforge import --source telegram --file telegram_result.json

# 從 QQ 匯入
personaforge import --source qq --file qq_messages.json

# 從 WhatsApp 匯入
personaforge import --source whatsapp --file whatsapp_chat.json

# 從通用 JSON 格式匯入
personaforge import --source json --file my_chats.json
```

**通用 JSON 格式範例：**

```json
[
  {"role": "user", "content": "你好呀！"},
  {"role": "assistant", "content": "嗨～好久不見！最近怎麼樣？"}
]
```

#### `personaforge filter` —— 隱私資訊過濾

對已匯入的聊天記錄執行隱私資訊偵測與脫敏處理。

```bash
# 標準模式（替換為佔位符）
personaforge filter

# 嚴格模式（直接刪除包含敏感資訊的訊息）
personaforge filter --strict
```

**內建偵測規則包括：**
- 📱 手機號碼（中國大陸 11 位 / 國際格式）
- 📧 電子信箱地址
- 🪪 身分證字號（18 位）
- 💳 銀行卡號（16-19 位）
- 🏠 詳細地址資訊
- 以及更多自訂規則...

#### `personaforge train` —— 訓練分身

分析聊天記錄並生成人格 Prompt，完成分身訓練。

```bash
# 使用 OpenAI 後端訓練
personaforge train --backend openai --model gpt-3.5-turbo

# 使用 Anthropic Claude 後端訓練
personaforge train --backend anthropic --model claude-3-haiku-20240307

# 使用 Ollama 本地模型訓練
personaforge train --backend ollama --model qwen2.5:7b
```

訓練過程會自動完成：
1. 對話風格分析（語氣詞、表達模式、話題偏好）
2. 生成人格 System Prompt
3. 提取 Few-shot 對話範例
4. 將訓練結果持久化到資料庫

#### `personaforge evaluate` —— 評估分身品質

對已訓練的分身進行多維度品質評估。

```bash
personaforge evaluate
```

**評估維度：**

| 維度 | 說明 |
|------|------|
| 🎨 風格一致性 | 分身回覆與原始對話風格的一致程度 |
| 💎 回覆品質 | 回覆的合理性、豐富度和自然度 |
| 🔗 對話連貫性 | 多輪對話中的上下文銜接能力 |
| 🪞 人格相似度 | 綜合評估分身與「真實你」的相似程度 |

#### `personaforge deploy` —— 部署分身

將訓練好的分身部署為可存取的服務。

```bash
# 部署為 Web 聊天服務
personaforge deploy --platform web
```

部署後可透過瀏覽器存取內建 Web 聊天介面，預設位址為 `http://0.0.0.0:8080`。可在配置檔中自訂 `host` 和 `port`。

#### `personaforge chat` —— 本地互動式對話

在終端中直接與分身進行對話，適合快速測試和調優。

```bash
personaforge chat
```

進入互動模式後，直接輸入訊息即可對話，輸入 `exit` 或按 `Ctrl+C` 退出。

#### `personaforge list` —— 列出已訓練的分身

查看所有已訓練的分身及其狀態資訊。

```bash
personaforge list
```

#### `personaforge export` —— 匯出分身資料

將分身資料匯出為不同格式。

```bash
# 匯出為 JSON 格式
personaforge export --format json

# 匯出為 Markdown 格式
personaforge export --format markdown
```

---

### ⚙️ 配置檔說明

配置檔位於 `~/.personaforge/config.yaml`，可參考專案根目錄下的 `config.example.yaml`。

```yaml
# LLM 後端配置
llm:
  openai:
    api_key: "your-api-key"          # OpenAI API 金鑰
    base_url: "https://api.openai.com/v1"  # API 位址（支援自訂代理）
    model: "gpt-3.5-turbo"           # 預設模型
  anthropic:
    api_key: "your-api-key"          # Anthropic API 金鑰
    model: "claude-3-haiku-20240307" # 預設模型
  ollama:
    base_url: "http://localhost:11434"  # Ollama 服務位址
    model: "qwen2.5:7b"             # 預設模型

# 訓練參數
training:
  default_backend: "openai"         # 預設 LLM 後端
  max_few_shot_examples: 20         # Few-shot 範例最大數量
  temperature: 0.8                  # 生成溫度

# 隱私過濾配置
privacy:
  strict_mode: false                # 嚴格模式開關
  custom_keywords: []               # 自訂敏感關鍵字

# 部署配置
deploy:
  web:
    host: "0.0.0.0"                # Web 服務監聽位址
    port: 8080                      # Web 服務連接埠
```

> 💡 **提示：** 如果你在國內使用 OpenAI API，可以在 `base_url` 中配置代理位址。

---

### 💡 設計思路與迭代規劃

#### 🏗️ 設計理念

PersonaForge 的設計遵循以下核心原則：

1. **簡單至上** —— 不引入不必要的複雜性。能用標準庫解決的絕不引入第三方依賴，能用 CLI 完成的絕不要求 GUI。
2. **隱私為本** —— 聊天記錄是最私密的個人資料。所有資料本地儲存，內建多層隱私保護機制。
3. **開放靈活** —— 不綁定任何 LLM 服務商，支援雲端 API 和本地模型，使用者擁有完全的選擇權。
4. **Prompt Engineering 驅動** —— 相比於需要大量算力的微調方案，PersonaForge 選擇透過精心設計的 Prompt 來實現人格復現。這種方式更輕量、更快速、更易於迭代。

#### 🔧 技術選型原因

| 技術 | 選擇原因 |
|------|----------|
| **Python 標準庫** | 零額外依賴，跨平台相容性好，CLI 和腳本生態成熟 |
| **httpx** | 唯一的外部依賴，支援非同步 HTTP 呼叫，同時相容 OpenAI 和 Anthropic API |
| **SQLite** | 嵌入式資料庫，無需安裝和配置，適合單機場景下的資料持久化 |
| **內建 HTTP 伺服器** | 基於 `http.server` 標準庫實現，無需 Nginx/Express 等額外元件 |

#### 🗺️ 後續迭代計畫

- [ ] 🔌 **更多平台適配** —— 支援 Discord、Slack、Line 等更多聊天平台
- [ ] 🧪 **A/B 測試框架** —— 對比不同 Prompt 策略的分身效果
- [ ] 📱 **行動端適配** —— Web 介面響應式優化，支援手機存取
- [ ] 🔄 **持續學習** —— 基於新對話持續優化分身表現
- [ ] 🌍 **多語言人格** —— 支援中英混合等多語言對話風格
- [ ] 📊 **視覺化分析面板** —— 對話風格分析結果的視覺化展示
- [ ] 🔐 **端到端加密** —— 聊天記錄匯入和儲存的加密保護

---

### 📦 打包與部署指南

#### 從原始碼安裝

```bash
git clone https://github.com/gitstq/PersonaForge.git
cd PersonaForge
pip install -r requirements.txt
pip install -e .
```

#### 使用 pip 直接安裝

```bash
pip install personaforge
```

#### Docker 部署（可選）

```bash
# 建置映像檔
docker build -t personaforge .

# 執行容器
docker run -it -p 8080:8080 -v ~/.personaforge:/root/.personaforge personaforge
```

#### 生產環境部署建議

- 使用 **Gunicorn** 或 **uvicorn** 替代內建 HTTP 伺服器以獲得更好的並發效能
- 配置 **Nginx** 反向代理實現 HTTPS 和負載平衡
- 使用 **systemd** 或 **supervisor** 管理程序，確保服務自動重啟

---

### 🤝 貢獻指南

我們歡迎並感謝所有形式的貢獻！無論是提交 Bug 回報、改進文件、還是提交程式碼 PR。

#### 🐛 提交 Bug

如果你發現了 Bug，請透過 [GitHub Issues](https://github.com/gitstq/PersonaForge/issues) 提交，並附上：

- 問題描述和重現步驟
- 執行環境資訊（Python 版本、作業系統等）
- 相關的錯誤日誌

#### 🔀 提交程式碼

1. Fork 本儲存庫
2. 建立特性分支：`git checkout -b feature/your-feature-name`
3. 提交變更：`git commit -m "feat: add your feature description"`
4. 推送分支：`git push origin feature/your-feature-name`
5. 提交 Pull Request

#### 📝 程式碼規範

- 遵循 PEP 8 編碼規範
- 為新功能撰寫單元測試
- 保持 CLI 介面向後相容
- 提交訊息遵循 [Conventional Commits](https://www.conventionalcommits.org/) 規範

---

### 📄 開源協議

本專案基於 [MIT License](https://opensource.org/licenses/MIT) 開源。

```
MIT License

Copyright (c) 2024 gitstq

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

你可以自由使用、修改和分發本專案，但請保留原始版權聲明和許可聲明。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---
---

## English

<p align="center">
  <a href="#简体中文">简体中文</a> &nbsp;|&nbsp;
  <a href="#繁體中文">繁體中文</a> &nbsp;|&nbsp;
  <a href="#english">English</a>
</p>

---

# PersonaForge

<p align="center">
  <strong>LLM-Powered Personalized AI Chat Persona Training & Deployment Tool</strong><br/>
  <sub>v1.0.0 &nbsp;|&nbsp; Python 3.8+ &nbsp;|&nbsp; MIT License</sub>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License" />
  <img src="https://img.shields.io/badge/Dependencies-httpx_only-orange.svg" alt="Zero Dependencies" />
</p>

---

### 🎉 Introduction

**PersonaForge** is a personalized AI chat persona training and deployment tool designed for developers and AI enthusiasts. Its core concept is simple: **use your real chat history to train an AI persona that "talks just like you."**

#### 🎯 What Problem Does It Solve?

Have you ever wondered ——

- How to make an AI assistant reply in **your own tone and style**?
- How to maintain a **style-consistent digital persona** on social platforms?
- How to preserve the **conversation memories and expression styles** of your loved ones?
- How to quickly build a **chatbot with a specific personality**?

PersonaForge was born to address these exact needs. It extracts language style, topic preferences, and expression patterns from your real chat history, then injects these characteristics into an LLM through intelligent Prompt Engineering, ultimately producing an AI persona that faithfully reproduces the way you speak.

#### 💡 Inspiration

The inspiration behind this project comes from a simple observation: **everyone's way of speaking is unique** — some people like to end messages with "haha," some prefer rhetorical questions, and some always send a sticker before saying anything. These subtle linguistic traits form our unique "conversational personality." PersonaForge's goal is to capture and reproduce these traits.

#### 🌟 Key Differentiators

| Feature | Description |
|---------|-------------|
| **Zero-Dependency Core** | Uses only Python standard library besides `httpx`. No Docker or complex setup needed — just `pip install` and go |
| **Privacy-First** | Built-in 13+ PII detection rules with strict mode support to protect your sensitive data |
| **Multi-LLM Backend** | Freely switch between OpenAI / Anthropic Claude / Ollama local models — no vendor lock-in |
| **Prompt Engineering Driven** | No GPU training required. Achieves persona reproduction through intelligent prompt generation — lightweight and efficient |
| **One-Click Deployment** | Built-in Web chat server and Web UI — no additional frontend development needed |
| **CLI-First** | All operations via command line, seamlessly fitting into developer workflows |

---

### ✨ Core Features

- 📥 **Multi-Platform Chat Import** —— Supports WeChat, QQ, Telegram, WhatsApp, and generic JSON format, covering all major messaging platforms
- 🔒 **Smart Privacy Filtering** —— 13+ regex-based detection rules for phone numbers, emails, ID cards, bank cards, addresses, and more. Supports custom keywords and strict mode
- 🧠 **Conversation Style Analysis** —— Automatically extracts tone word frequency, expression pattern characteristics, and topic preference distribution to build a complete linguistic profile
- 🎭 **Persona Reproduction Training** —— Generates a **Persona System Prompt** and **Few-shot Examples** based on analysis results, achieving high-fidelity style reproduction via Prompt Engineering
- 🔌 **Multi-LLM Backend Support** —— OpenAI GPT series, Anthropic Claude series, and Ollama local models — one tool to connect all mainstream LLMs
- 📊 **Persona Similarity Evaluation** —— Four-dimensional scoring system: **Style Consistency**, **Response Quality**, **Conversation Coherence**, and **Persona Similarity** for quantified persona quality assessment
- 🌐 **One-Click Web Deployment** —— Built-in HTTP chat server + Web UI. Start and use immediately — no additional frontend frameworks required
- 💬 **Local Interactive Chat** —— Chat with your persona directly in the terminal for rapid testing and fine-tuning
- 💾 **SQLite Data Persistence** —— All data stored locally, secure and controllable, with export support for JSON / Markdown

---

### 🚀 Quick Start

#### 📋 Prerequisites

- **Python** 3.8 or higher
- **pip** package manager
- (Optional) OpenAI / Anthropic API key, or locally installed Ollama

#### 📦 Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/PersonaForge.git
cd PersonaForge

# Install dependencies (only httpx as an external dependency)
pip install -r requirements.txt

# Install in development mode
pip install -e .
```

#### ⚡ Five-Minute Guide

```bash
# 1️⃣ Initialize project configuration
personaforge init

# 2️⃣ Edit the config file and fill in your API keys
#    Config file is located at ~/.personaforge/config.yaml
#    Refer to config.example.yaml in the project root

# 3️⃣ Import chat history (JSON format as an example)
personaforge import --source json --file my_chats.json

# 4️⃣ Filter privacy information (strict mode recommended)
personaforge filter --strict

# 5️⃣ Train your AI persona
personaforge train --backend openai --model gpt-3.5-turbo

# 6️⃣ Evaluate persona quality
personaforge evaluate

# 7️⃣ Chat with your persona in the terminal
personaforge chat

# 8️⃣ Deploy to Web
personaforge deploy --platform web
```

Once deployed, open your browser and visit `http://localhost:8080` to start chatting with your AI persona!

---

### 📖 Detailed Usage Guide

#### `personaforge init` — Initialize Project

Creates the default configuration file and project directory structure.

```bash
personaforge init
```

After initialization, the following will be created in `~/.personaforge/`:
- `config.yaml` — Main configuration file
- `personaforge.db` — SQLite database (automatically created on first use of other commands)

#### `personaforge import` — Import Chat History

Imports chat history from different platforms and stores it in the local database.

```bash
# Import from WeChat
personaforge import --source wechat --file wechat_export.json

# Import from Telegram export
personaforge import --source telegram --file telegram_result.json

# Import from QQ
personaforge import --source qq --file qq_messages.json

# Import from WhatsApp
personaforge import --source whatsapp --file whatsapp_chat.json

# Import from generic JSON format
personaforge import --source json --file my_chats.json
```

**Generic JSON format example:**

```json
[
  {"role": "user", "content": "Hey there!"},
  {"role": "assistant", "content": "Hi! Long time no see! How have you been?"}
]
```

#### `personaforge filter` — Privacy Information Filtering

Performs privacy information detection and anonymization on imported chat history.

```bash
# Standard mode (replace with placeholders)
personaforge filter

# Strict mode (remove messages containing sensitive information entirely)
personaforge filter --strict
```

**Built-in detection rules include:**
- 📱 Phone numbers (various formats)
- 📧 Email addresses
- 🪪 ID card numbers
- 💳 Bank card numbers (16-19 digits)
- 🏠 Detailed address information
- And more custom rules...

#### `personaforge train` — Train Persona

Analyzes chat history and generates persona prompts to complete persona training.

```bash
# Train with OpenAI backend
personaforge train --backend openai --model gpt-3.5-turbo

# Train with Anthropic Claude backend
personaforge train --backend anthropic --model claude-3-haiku-20240307

# Train with Ollama local model
personaforge train --backend ollama --model qwen2.5:7b
```

The training process automatically completes:
1. Conversation style analysis (tone words, expression patterns, topic preferences)
2. Persona System Prompt generation
3. Few-shot conversation example extraction
4. Persisting training results to the database

#### `personaforge evaluate` — Evaluate Persona Quality

Performs multi-dimensional quality assessment on trained personas.

```bash
personaforge evaluate
```

**Evaluation Dimensions:**

| Dimension | Description |
|-----------|-------------|
| 🎨 Style Consistency | How consistently the persona's responses match the original conversation style |
| 💎 Response Quality | The reasonableness, richness, and naturalness of responses |
| 🔗 Conversation Coherence | Contextual continuity in multi-turn conversations |
| 🪞 Persona Similarity | Overall assessment of how closely the persona resembles the "real you" |

#### `personaforge deploy` — Deploy Persona

Deploys a trained persona as an accessible service.

```bash
# Deploy as a Web chat service
personaforge deploy --platform web
```

After deployment, you can access the built-in Web chat interface via your browser at `http://0.0.0.0:8080`. Customize `host` and `port` in the configuration file.

#### `personaforge chat` — Local Interactive Chat

Chat directly with your persona in the terminal — ideal for rapid testing and fine-tuning.

```bash
personaforge chat
```

In interactive mode, simply type your message to chat. Type `exit` or press `Ctrl+C` to quit.

#### `personaforge list` — List Trained Personas

View all trained personas and their status information.

```bash
personaforge list
```

#### `personaforge export` — Export Persona Data

Exports persona data in different formats.

```bash
# Export as JSON format
personaforge export --format json

# Export as Markdown format
personaforge export --format markdown
```

---

### ⚙️ Configuration

The configuration file is located at `~/.personaforge/config.yaml`. Refer to `config.example.yaml` in the project root for a complete example.

```yaml
# LLM backend configuration
llm:
  openai:
    api_key: "your-api-key"          # OpenAI API key
    base_url: "https://api.openai.com/v1"  # API endpoint (supports custom proxy)
    model: "gpt-3.5-turbo"           # Default model
  anthropic:
    api_key: "your-api-key"          # Anthropic API key
    model: "claude-3-haiku-20240307" # Default model
  ollama:
    base_url: "http://localhost:11434"  # Ollama service address
    model: "qwen2.5:7b"             # Default model

# Training parameters
training:
  default_backend: "openai"         # Default LLM backend
  max_few_shot_examples: 20         # Maximum number of few-shot examples
  temperature: 0.8                  # Generation temperature

# Privacy filtering configuration
privacy:
  strict_mode: false                # Strict mode toggle
  custom_keywords: []               # Custom sensitive keywords

# Deployment configuration
deploy:
  web:
    host: "0.0.0.0"                # Web service listen address
    port: 8080                      # Web service port
```

> 💡 **Tip:** If you need to use a proxy for OpenAI API access, you can configure a custom proxy URL in the `base_url` field.

---

### 💡 Design Philosophy & Roadmap

#### 🏗️ Design Principles

PersonaForge is built on the following core principles:

1. **Simplicity First** —— No unnecessary complexity. If the standard library can do it, no third-party dependency is introduced. If the CLI can do it, no GUI is required.
2. **Privacy by Design** —— Chat history is the most personal of data. All data is stored locally with built-in multi-layer privacy protection.
3. **Open & Flexible** —— No vendor lock-in. Supports both cloud APIs and local models — users have complete freedom of choice.
4. **Prompt Engineering Driven** —— Instead of compute-intensive fine-tuning, PersonaForge uses carefully crafted prompts to achieve persona reproduction. This approach is lighter, faster, and easier to iterate on.

#### 🔧 Technology Choices

| Technology | Rationale |
|------------|-----------|
| **Python Standard Library** | Zero extra dependencies, excellent cross-platform compatibility, mature CLI and scripting ecosystem |
| **httpx** | The only external dependency — supports async HTTP calls and is compatible with both OpenAI and Anthropic APIs |
| **SQLite** | Embedded database — no installation or configuration needed, ideal for single-machine data persistence |
| **Built-in HTTP Server** | Based on the `http.server` standard library — no Nginx/Express or other external components required |

#### 🗺️ Roadmap

- [ ] 🔌 **More Platform Adapters** —— Support for Discord, Slack, Line, and more messaging platforms
- [ ] 🧪 **A/B Testing Framework** —— Compare persona quality across different prompt strategies
- [ ] 📱 **Mobile Responsive UI** —— Responsive Web interface optimization for mobile access
- [ ] 🔄 **Continuous Learning** —— Ongoing persona improvement based on new conversations
- [ ] 🌍 **Multilingual Personas** —— Support for mixed-language conversation styles (e.g., Chinese-English)
- [ ] 📊 **Visual Analytics Dashboard** —— Visual representation of conversation style analysis results
- [ ] 🔐 **End-to-End Encryption** —— Encrypted protection for chat history import and storage

---

### 📦 Packaging & Deployment Guide

#### Install from Source

```bash
git clone https://github.com/gitstq/PersonaForge.git
cd PersonaForge
pip install -r requirements.txt
pip install -e .
```

#### Install via pip

```bash
pip install personaforge
```

#### Docker Deployment (Optional)

```bash
# Build the image
docker build -t personaforge .

# Run the container
docker run -it -p 8080:8080 -v ~/.personaforge:/root/.personaforge personaforge
```

#### Production Deployment Recommendations

- Use **Gunicorn** or **uvicorn** instead of the built-in HTTP server for better concurrency performance
- Configure **Nginx** as a reverse proxy for HTTPS and load balancing
- Use **systemd** or **supervisor** for process management to ensure automatic service restarts

---

### 🤝 Contributing

We welcome and appreciate contributions of all forms — whether it's filing bug reports, improving documentation, or submitting code PRs.

#### 🐛 Reporting Bugs

If you find a bug, please file it via [GitHub Issues](https://github.com/gitstq/PersonaForge/issues) and include:

- A description of the issue and steps to reproduce
- Your runtime environment (Python version, OS, etc.)
- Relevant error logs

#### 🔀 Submitting Code

1. Fork this repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Commit your changes: `git commit -m "feat: add your feature description"`
4. Push the branch: `git push origin feature/your-feature-name`
5. Submit a Pull Request

#### 📝 Code Standards

- Follow PEP 8 coding conventions
- Write unit tests for new features
- Maintain backward compatibility of CLI interfaces
- Follow the [Conventional Commits](https://www.conventionalcommits.org/) specification for commit messages

---

### 📄 License

This project is licensed under the [MIT License](https://opensource.org/licenses/MIT).

```
MIT License

Copyright (c) 2024 gitstq

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

You are free to use, modify, and distribute this project, provided you retain the original copyright and license notices.

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
