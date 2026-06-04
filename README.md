# 热浪引擎 🔥

> 每天几分钟，补平信息差。

全自动热点短视频生成器，可用于生成与热点话题相关的短视频内容，帮助使用者快速制作短视频从而成功起号。

---

> **🌊 这是 Hot Wave 的引擎/源代码仓库。**  
> 如果你想要完整的 AI 视频创作助手（含对话式 ReAct 循环），请前往：  
> **https://github.com/mobai096/hotwave**  
>
> Hot Wave = 热浪引擎（本仓库） + AI 大脑（ReAct 循环 + 对话界面）

---



## 🚀 一分钟上手

```bash
# 1. 安装
pip install -e .

# 2. 确保装了 FFmpeg
apt install ffmpeg          # Linux
brew install ffmpeg         # Mac
choco install ffmpeg        # Windows (choco)
# 或 https://ffmpeg.org/download.html

# 3. 启动
热浪引擎 web
# 浏览器自动打开 http://127.0.0.1:5000
```

或者双击启动脚本（无需敲命令）：

| 系统 | 脚本 |
|------|------|
| Windows | 双击 `start.bat` |
| Linux / Mac | 双击 `start.sh` 或在终端运行 `bash start.sh` |

## 📖 使用流程

```
① 填 API Key  ──→  ② 调参数  ──→  ③ 爬热点  ──→  ④ 选事件  ──→  ⑤ 出视频
   DeepSeek       时长/主题      转圈等待      选1-2个       预览下载
   OpenAI         装饰/数量                                 保存到本地
```

### 你需要准备

| 项目 | 说明 | 费用 |
|------|------|------|
| **AI API Key** | 用于写文案，支持 DeepSeek / OpenAI | DeepSeek ≈ 几毛钱/天 |
| **FFmpeg** | 用于视频合成 | 免费 |
| **Pexels Key (可选)** | 自动搜索视频素材，不填则用纯色背景 | 免费，200次/小时 |
| **自己的视频 (可选)** | 不想用自动搜素材，可以自己传视频 | - |

### 获取 API Key

- **DeepSeek**: [platform.deepseek.com/api_keys](https://platform.deepseek.com/api_keys)（推荐，便宜）
- **OpenAI**: [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
- **Pexels**: [www.pexels.com/api](https://www.pexels.com/api)（免费）

## 🏗️ 项目架构

```
6大平台热搜 ──→ 事件聚类 ──→ LLM写文案 ──→ TTS配音 ──→ 配素材 ──→ 出视频
    微博              关键词匹配      DeepSeek        Edge-TTS    Pexels
    百度                              OpenAI                    或用户上传
    知乎                              (可自选模型)
    今日头条
    B站
    抖音
```

## ⚠️ 关于视频素材

项目目前使用 **Pexels 免费视频库** 自动搜索素材，按事件关键词匹配。

**局限性：** Pexels 上的视频是通用素材（城市街拍、自然风光等），和具体热点事件的现场画面不匹配。比如"小学六一晚会"这个热点，Pexels 搜出来的是普通校园场景，不是真正的晚会现场。

**建议：**
- 如果你需要跟热点事件高度匹配的画面，使用 **"我自己提供视频"** 模式，上传你自己的素材
- 或者等后续版本接入 B站视频搜索

## 🔒 隐私

**所有数据在本地处理，API Key 不会上传到任何第三方服务器。**
但仍请注意不要向他人透露您的 API 密钥。

## 🙏 致谢

- [DailyHotApi](https://github.com/imsyy/DailyHotApi) — 项目初期参考了其多平台热榜接口的实现思路（知乎、今日头条等）
- [Pexels](https://www.pexels.com) — 提供免费可商用的视频素材
- [Huashu Design](https://github.com/openclaw) — Web 前端设计参考
- 各平台提供的公开 API 接口

## 📄 License

MIT
