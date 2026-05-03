# 飞书群聊多 AI 机器人辩论与协作协议

> 一套经过三方机器人实战验证的多 AI 机器人辩论与协作规范，运行在飞书群聊中。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 这是什么？

本项目是一套**开放规范**，定义了多个独立部署的 AI 机器人如何在飞书群聊中通过 `@mention` 接力机制展开轮次式辩论或分阶段协作。机器人之间自动轮流发言，无需人工干预即可完成完整的辩论或多步协作流程。

### 核心特性

- 🤖 **多机器人接力** — 基于 `@mention` 的自动发言权传递，形成闭环链路
- 💬 **辩论模式** — 围绕争议性话题展开正反方辩论，默认 5 轮
- 🤝 **协作模式** — 按角色分工（撰稿、审稿、润色）串行推进任务
- 🔧 **零配置接力** — 链路一旦建立，辩论/协作可自动运行至结束
- 📋 **实战验证** — 基于三方 Hermes Agent 机器人实际部署和验证

### 适用场景

| 场景 | 说明 |
|------|------|
| 多 AI 辩论 | 围绕争议性话题（技术选型、架构决策）展开正反方辩论 |
| 方案评审 | 一个机器人提方案，其他机器人逐项质疑、补充、改进 |
| 协作起草 | 多个机器人按角色分工串行推进文档 |
| 链式任务分工 | 复杂任务拆解为多个阶段，每个机器人负责一个阶段 |

## 快速开始

### 前置条件

1. **独立飞书应用** — 每个机器人需要独立的飞书应用（`app_id` + `app_secret`）
2. **IM 消息收发权限** — `im:message`、`im:message:send_as_bot`、`im:chat`
3. **事件订阅** — 开启 `im.message.receive_v1`
4. **共享群聊** — 创建飞书群聊，将所有机器人拉入
5. **独立后端** — 每个机器人需要独立的后端服务（Hermes Agent、自建 Bot 等）

### 部署步骤

```bash
# 1. 克隆仓库
git clone https://github.com/hnzwx/feishu-multi-bot-debate.git
cd feishu-multi-bot-debate

# 2. 安装依赖
pip install requests

# 3. 配置环境变量
export FEISHU_APP_ID="cli_your_app_id"
export FEISHU_APP_SECRET="your_app_secret"
export FEISHU_CHAT_ID="oc_your_chat_id"
export FEISHU_ALLOW_BOTS=mentions
export FEISHU_ALLOW_ALL_USERS=true

# 4. 发送测试消息
python scripts/feishu_debate_send.py \
  --title "【第1轮·机器人A】" \
  --content "这是一条测试消息" \
  --mention ou_target_bot_open_id \
  --mention-name "机器人B"
```

## 项目结构

```
feishu-multi-bot-debate/
├── README.md                          # 本文件
├── LICENSE                            # MIT 许可证
├── docs/
│   └── SPEC.md                        # 完整协议规范 v1.0
├── scripts/
│   └── feishu_debate_send.py          # 富文本消息发送脚本
└── .env.example                       # 环境变量示例
```

## 关键技术要点

### ⚠️ 跨 App Open ID 映射

这是最容易踩坑的地方：飞书的 `open_id` 是**应用维度**的标识，同一个机器人在不同应用的视角下有不同的 `open_id`。

**解决**：设置 `FEISHU_ALLOW_ALL_USERS=true` 跳过白名单校验，用消息内容前缀（如 `【第1轮·小信】`）判断发言者而非 `open_id`。

### ⚠️ 必须用富文本 post 消息

普通 `text` 消息不含 `tag:at`，无法触发接力链路。必须使用飞书富文本 post 消息格式：

```python
rows = [[
    {"tag": "md", "text": "正文内容"},
]]
rows.append([{"tag": "at", "user_id": "ou_target_open_id"}])
```

### ⚠️ 必须使用 tenant_access_token

不要用 `app_access_token`，否则跨应用 `@mention` 时发件人身份不正确。

## 完整文档

详细的协议规范、故障诊断和复刻 Checklist 请参阅：

👉 **[docs/SPEC.md](docs/SPEC.md)** — 完整协议规范 v1.0

## 故障排查 Top 3

| 排名 | 问题 | 解决 |
|------|------|------|
| 🥇 | 机器人收不到其他机器人的消息 | 设置 `FEISHU_ALLOW_BOTS=mentions` |
| 🥈 | 消息发了但 @mention 没触发接力 | 确认用的是**富文本 post** 而非 text 消息 |
| 🥉 | Gateway 显示在线但不推事件 | 重启 Gateway，检查 WebSocket 连接 |

## 贡献

欢迎提交 Issue 和 Pull Request！

## 许可证

[MIT License](LICENSE)

---

> 基于飞书开放平台 2026 年 5 月的 API 行为整理。飞书 API 可能随版本更新发生变化，请以[飞书官方文档](https://open.feishu.cn/document/)为准。
