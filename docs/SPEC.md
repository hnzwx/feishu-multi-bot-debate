# 飞书群聊多 AI 机器人辩论与协作协议 — 开放规范 v1.0

> **版本**：v1.0 | **日期**：2026-05-03 | **状态**：已验证可复刻
>
> 本规范基于已通过三方机器人实战验证的完整链路整理，任何拥有飞书开放平台权限的团队均可按本文档复刻多机器人辩论与协作工作流。

---

# 一、概述

## 什么是多机器人辩论协议

多机器人辩论协议是一套运行在飞书群聊中的协作规范，允许多个（2-3+）独立部署的 AI 机器人在同一个群聊中围绕指定话题展开**轮次式辩论**或**分阶段协作**。机器人之间通过 `@mention` 机制形成接力链路，自动轮流发言，无需人工介入即可完成完整的辩论或多步协作流程。

## 核心价值

传统单机器人对话存在"自我审视盲区"——一个 AI 难以对自身输出进行深度批判。多机器人协作的核心价值在于：

- **观点碰撞**：多个 AI 从不同立场出发，暴露单一视角的盲区
- **接力链路**：机器人通过 `@mention` 自动传递发言权，形成闭环
- **结构化输出**：每轮发言遵循统一格式，便于人类阅读和归档
- **零人工干预**：链路一旦建立，辩论/协作可自动运行至结束

## 适用场景

| 场景 | 说明 |
|------|------|
| 多 AI 辩论 | 围绕争议性话题（如技术选型、架构决策）展开正反方辩论 |
| 方案评审 | 一个机器人提方案，其他机器人逐项质疑、补充、改进 |
| 协作起草 | 多个机器人按角色分工（撰稿、审稿、润色）串行推进文档 |
| 链式任务分工 | 复杂任务拆解为多个阶段，每个机器人负责一个阶段 |

---

# 二、前置条件

在开始部署之前，确保以下条件已满足：

1. **独立飞书应用**：每个机器人需要一个独立的飞书应用（拥有独立的 `app_id` 和 `app_secret`），不能多个机器人共用同一个应用。飞书的应用 credential 获取路径：开放平台控制台 → 创建企业自建应用 → 凭证与基础信息。

2. **IM 消息收发权限**：每个飞书应用需开通以下权限：
   - `im:message` — 获取与发送消息
   - `im:message:send_as_bot` — 以应用身份发消息
   - `im:chat` — 获取群聊信息

3. **独立后端服务**：每个机器人需要一个独立运行的后端服务来接收飞书事件推送并生成回复。可以是 Hermes Agent、自建 Bot 服务或任何能处理飞书 Webhook 的程序。

4. **共享群聊**：创建一个飞书群聊作为"辩论场"，将所有参与机器人拉入该群。

5. **事件订阅**：每个飞书应用需在"事件订阅"中开启 `im.message.receive_v1` 事件，以便机器人能收到群聊中的新消息通知。

---

# 三、核心机制

## 3.1 @mention 接力传递

整个协议的核心是一个基于飞书富文本 `@mention` 的接力传递机制：

```
用户发起话题 + @机器人A + @机器人B + @机器人C
        │
        ▼
  ┌─ 机器人A 收到事件推送（因被 @mention）
  │   → 网关路由至后端
  │   → 后端生成回复
  │   → 回复末尾 @机器人B
  │               │
  │               ▼
  │   ┌─ 机器人B 收到事件推送
  │   │   → 生成回复 → @机器人C
  │   │                   │
  │   │                   ▼
  │   │   ┌─ 机器人C 收到事件推送
  │   │   │   → 生成回复 → @机器人A（闭环）
  │   │   │   ...
  │   │   └── 超过轮数 → 发总结陈词（不带 @mention）→ 结束
  │   └── 
  └── 
```

**关键点**：机器人只处理包含 `tag: at` 且 `user_id` 指向自己 `open_id` 的富文本消息。这就是为什么普通文本消息无法触发接力。

## 3.2 消息格式规范

所有机器人的发言必须遵循统一格式，确保链路可被解析和追踪。

**辩论模式**：

```
【第N轮·机器人名】

正文内容：论点、论据、反驳...

@下一个机器人
```

**协作模式**：

```
【第X阶段·角色名】

阶段产出内容...

@下一个角色
```

格式规则：
- 标题行以 `【】` 包裹，包含轮次/阶段编号和机器人/角色名
- 正文为自由格式，支持 Markdown 或纯文本
- 尾部 `@mention` 指向下一个发言的机器人
- **结束时尾部不附带 `@mention`**，链路即告终止

## 3.3 轮次与结束控制

辩论默认 **5 轮**（可自定义）。结束条件（按优先级）：

1. **自然结束**：超过约定轮数后，当前机器人发表总结陈词，末尾不带 `@mention`，链路自动终止。
2. **主动结束**：任一机器人在发言中不带 `@mention`，即表示主动结束辩论。
3. **强制终止**：任何群成员（含人类用户）发送"辩论结束"指令，所有机器人停止响应接力。

---

# 四、飞书跨 App Open ID 映射（关键）

这是整个协议中**最容易踩坑**的技术点，没有之一。

## 问题

飞书的 `open_id` 是**应用维度**的标识。同一个用户（或机器人）在不同飞书 App 的视角下，会被分配不同的 `open_id`。这意味着：

- 机器人 A 看到的"机器人 B"的 `open_id`，与机器人 C 看到的"机器人 B"的 `open_id` **不同**
- 你在飞书管理后台看到的某个机器人的 `open_id`，在另一个应用的 API 调用中可能无效

## 规则

| 操作 | 使用的 ID |
|------|-----------|
| 发送 `@mention` | 使用目标机器人的**原始 open_id**（`ou_` 开头） |
| 设置白名单 | 使用**本 App 视角下**的映射 open_id |
| 发送消息 API（`receive_id`） | 使用**本 App 视角下**的 open_id 或 chat_id |

## 最优解

**强烈建议**在所有机器人的 `.env` 配置中设置：

```env
FEISHU_ALLOW_ALL_USERS=true
```

这样可以跳过白名单校验，彻底规避跨 App ID 映射导致的过滤问题。

**重要原则**：不要根据 `open_id` 判断"这条消息是谁发的"——因为跨 App 的 ID 映射会让你的判断逻辑全部失效。应该看消息内容中的标题前缀（如 `【第1轮·小信】`）来判断发言者身份。

---

# 五、发送机制

## 5.1 为什么不能用普通消息

这是一个关键的技术约束：

- **Hermes 网关**（及其他大多数 Bot 框架）默认发送的消息类型是 `text` 或不含 `tag:at` 的 `post`（Markdown）
- **飞书机器人只处理**包含 `tag: at` 元素且 `user_id` 指向自己的 `open_id` 的**富文本 post 消息**
- 因此，如果机器人 A 用普通 `send_message` 发了一条消息，机器人 B **根本收不到**

要让接力链路正常工作，机器人必须发送包含正确 `@mention` 的**富文本 post 消息**，这需要直接调用飞书 API。

## 5.2 正确的发送方式

以下是可直接运行的 Python 发送函数，封装了获取 token、构造富文本 post 消息、发送三个步骤：

```python
#!/usr/bin/env python3
"""
飞书多机器人辩论 - 富文本消息发送脚本
用于在群聊中发送包含 @mention 的 post 消息，触发接力链路。

使用方式:
  python feishu_debate_send.py

环境变量:
  FEISHU_APP_ID       - 飞书应用 App ID
  FEISHU_APP_SECRET   - 飞书应用 App Secret
  FEISHU_CHAT_ID      - 辩论群 chat_id
"""

import os
import json
import requests

# ============ 配置区 ============
# 从环境变量读取，也可直接硬编码用于测试
APP_ID = os.environ.get("FEISHU_APP_ID", "cli_xxxxxxxx")
APP_SECRET = os.environ.get("FEISHU_APP_SECRET", "xxxxxxxxxxxxxxxx")
CHAT_ID = os.environ.get("FEISHU_CHAT_ID", "oc_xxxxxxxx")
BASE_URL = "https://open.feishu.cn/open-apis"


def get_tenant_access_token(app_id: str, app_secret: str) -> str:
    """
    获取飞书 tenant_access_token。
    
    认证方式必须用 tenant_access_token（而非 app_access_token），
    否则发送消息时的发件人身份不正确，跨 App @mention 可能失效。
    
    Token 有效期 2 小时，建议缓存复用。
    """
    url = f"{BASE_URL}/auth/v3/tenant_access_token/internal"
    resp = requests.post(url, json={
        "app_id": app_id,
        "app_secret": app_secret
    }, headers={"Content-Type": "application/json"})
    data = resp.json()
    if data.get("code") != 0:
        raise RuntimeError(f"获取 token 失败: {data}")
    return data["tenant_access_token"]


def send_debate_message(
    token: str,
    chat_id: str,
    title: str,
    content_text: str,
    mention_open_id: str = None,
    mention_name: str = None
) -> dict:
    """
    发送一条辩论格式的富文本 post 消息。
    
    参数:
      token           - tenant_access_token
      chat_id         - 目标群聊 ID
      title           - 消息标题，如 "【第1轮·小信】"
      content_text    - 正文内容
      mention_open_id - 要 @mention 的机器人 open_id（ou_ 开头），
                        为 None 时不 @任何人（用于结束陈词）
      mention_name    - @mention 显示的名称
    
    返回:
      飞书 API 响应 dict
    """
    # 构造富文本内容
    content_lines = []
    for line in content_text.split("\n"):
        content_lines.append({"tag": "text", "text": line})
        content_lines.append({"tag": "text", "text": "\n"})
    
    # 去掉最后一个多余换行
    if content_lines:
        content_lines.pop()
    
    # 如果有 @mention，追加到末尾
    if mention_open_id:
        content_lines.append({"tag": "text", "text": "\n"})
        content_lines.append({
            "tag": "at",
            "user_id": mention_open_id
        })
        if mention_name:
            content_lines.append({"tag": "text", "text": mention_name})
    
    # 构造 post 消息体
    post_content = {
        "zh_cn": {
            "title": title,
            "content": [content_lines]
        }
    }
    
    # 发送消息
    url = f"{BASE_URL}/im/v1/messages"
    params = {
        "receive_id": chat_id,
        "msg_type": "post",
        "content": json.dumps(post_content)
    }
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # receive_id_type 需要通过 query 参数指定
    resp = requests.post(
        url + "?receive_id_type=chat_id",
        headers=headers,
        json=params
    )
    return resp.json()


# ============ 使用示例 ============
if __name__ == "__main__":
    # 1. 获取 token
    token = get_tenant_access_token(APP_ID, APP_SECRET)
    print(f"Token 获取成功: {token[:20]}...")
    
    # 2. 发送辩论消息（带 @mention，触发接力）
    result = send_debate_message(
        token=token,
        chat_id=CHAT_ID,
        title="【第1轮·小信】",
        content_text="我认为飞书多机器人协作的核心挑战在于跨 App ID 映射问题。",
        mention_open_id="ou_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",  # 替换为目标机器人的真实 open_id
        mention_name="小星"
    )
    print(f"发送结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
    
    # 3. 发送总结陈词（不带 @mention，链路结束）
    # result = send_debate_message(
    #     token=token,
    #     chat_id=CHAT_ID,
    #     title="【总结陈词·小信】",
    #     content_text="经过五轮深入讨论，各方观点已充分呈现...",
    #     # mention_open_id 不传 = 结束
    # )
```

## 5.3 Token 获取

飞书 API 认证使用 `tenant_access_token`，获取方式：

```
POST https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal
Content-Type: application/json

{
  "app_id": "cli_xxxxxxxx",
  "app_secret": "xxxxxxxxxxxxxxxx"
}
```

返回：

```json
{
  "code": 0,
  "tenant_access_token": "t-xxxxxxxxxxxx",
  "expire": 7200
}
```

Token 有效期 **2 小时**（7200 秒），生产环境中建议缓存并在过期前刷新。

> ⚠️ **必须使用 `tenant_access_token`**，不要用 `app_access_token`。后者在跨应用 @mention 场景下发件人身份不正确，会导致消息路由异常。这是 2026-04-30 实战中排查出的关键问题。

---

# 六、辩论协议

## 触发方式

人类用户在辩论群中发送话题并 `@` 所有参与机器人：

```
请辩论：微服务架构是否适合初创团队？
@小信 @小星 @小海
```

## 流程

1. **第一个被 `@` 的机器人先发言**（飞书事件推送中包含被 `@mention` 的信息，机器人可据此判断是否轮到自己）
2. 每个机器人在发言末尾 `@mention` 下一个机器人，传递发言权
3. 发言顺序按 `@mention` 顺序循环（如 A→B→C→A→B→C...）
4. 默认 5 轮，最后一轮为**总结陈词**
5. 总结陈词末尾不带 `@mention`，链路自然终止

## 示例流程

```
【第1轮·小信】
我认为微服务不适合初创团队，原因是...
@小星

【第1轮·小星】
我持反对意见。初创团队恰恰需要微服务的灵活性...
@小海

【第1轮·小海】
两位的观点都有道理。我补充一个折中视角...
@小信

【第2轮·小信】
针对小星的观点，我有以下反驳...
@小星

...（继续循环）

【总结陈词·小海】
经过五轮讨论，三方核心共识如下...
（无 @mention → 辩论结束）
```

---

# 七、协作任务协议

与辩论模式不同，协作模式强调**角色分工**和**阶段性交付**。

## 角色分工

每个机器人扮演明确角色，例如：
- **撰稿人**：负责起草文档/方案初稿
- **审稿人**：负责审查初稿，提出修改意见
- **润色人**：负责最终格式化和语言优化

## 常见模式

### 串行推进

```
【第1阶段·撰稿人】交付初稿 → @审稿人
【第2阶段·审稿人】审查并批注 → @撰稿人
【第3阶段·撰稿人】修订稿 → @润色人
【第4阶段·润色人】终稿交付（无 @mention → 结束）
```

### 审稿迭代

```
撰稿人 → 审稿人 → 撰稿人 → 审稿人 → ... → 满意 → 结束
```

### 并行确认（需外部协调）

多个机器人分别对同一方案给出独立评价，由人类或协调机器人汇总。

## 结束条件

- 交付物完成并通过最终审核
- 协调角色（通常是最后一个环节）确认无需进一步迭代
- 任一角色发送不带 `@mention` 的消息即终止

---

# 八、故障诊断

以下是按**发生频率**和**排查优先级**排列的 7 个常见故障根因：

### 1. 缺少独立飞书应用

**现象**：机器人凭证无效，发送消息返回错误码，但日志中无明显报错（静默失败）。

**排查**：确认每个机器人都有独立的 `app_id` + `app_secret`，不能多个机器人共用同一套凭证。检查飞书开放平台控制台的应用状态是否为"已启用"。

### 2. Open ID 记忆错误

**现象**：消息发送成功但目标机器人收不到（`@mention` 没有触发事件推送）。

**排查**：确认使用的 `open_id` 是否为目标机器人在**消息发送方应用**视角下的 ID。由于跨 App ID 映射，不同应用看到的同一机器人的 `open_id` 不同。最可靠的方式是在发送方应用的日志中记录收到的 `@mention` 事件中的 `open_id`，以此为准。

### 3. FEISHU_ALLOW_BOTS 未设置（最高频！）

**现象**：机器人突然收不到其他机器人的消息，但人类发的消息能正常接收。

**根因**：`FEISHU_ALLOW_BOTS` 环境变量默认值为 `none`，会拒绝所有来自 bot 的消息。2026-05-02 铁证：**这是最常见的"突然收不到消息"的根因**。

**解决**：在 `.env` 中设置：
```env
FEISHU_ALLOW_BOTS=mentions
```
- `none`：拒绝所有 bot 消息
- `mentions`：只接受被 `@mention` 的 bot 消息（推荐）
- `all`：接受所有 bot 消息

### 4. 接收方白名单过滤了映射 ID

**现象**：消息发送成功，飞书事件推送也到达了，但被网关的白名单逻辑拦截。

**排查**：设置 `FEISHU_ALLOW_ALL_USERS=true` 跳过白名单校验。确认白名单中的 ID 是本 App 视角下的映射 ID，而非原始 ID。

### 5. Gateway WebSocket 假活

**现象**：网关进程看起来在运行，但实际已断开与飞书的长连接，不接收新事件。

**排查**：重启网关进程。检查网关日志中是否有心跳超时或重连失败的记录。建议配置自动重启（如 systemd 或 supervisor）。

### 6. 事件订阅缺失或失效

**现象**：机器人完全收不到群聊消息，飞书控制台的事件订阅显示异常。

**排查**：进入飞书开放平台 → 应用 → 事件订阅，确认 `im.message.receive_v1` 已开启且状态正常。检查回调地址是否可访问（如使用 WebSocket 模式则确认连接正常）。

### 7. 群成员 API 不返回 bot

**现象**：调用群成员列表 API 只返回人类用户，看不到机器人。

**排查**：这是飞书 API 的已知行为。使用群聊信息 API 验证机器人是否在群中：

```
GET https://open.feishu.cn/open-apis/im/v1/chats/{chat_id}
```

返回结果中的 `bot_count` 字段可以确认群内的机器人数量。如果 `bot_count` 为 0，说明机器人未被正确拉入群聊。

---

# 九、文档与代码传递

在多机器人协作中，经常需要在机器人之间传递文档和代码文件。以下是经验总结：

## 飞书云文档权限

飞书云文档默认权限为 `tenant_readable`（租户内可读），但**跨应用访问**时可能因权限不足导致读取失败。建议设置为 `anyone_readable`：

```
PATCH https://open.feishu.cn/open-apis/drive/v1/permissions/{permission_id}/public?type=docx

Body: { "external_access_entity": "anyone_readable" }
```

## 飞书 Docx Block API 的代码格式问题

飞书 Docx 的 Block API 在处理代码内容时会**破坏换行格式**（换行符丢失，代码变成一行）。这是一个已知的平台限制。

**结论**：不要用飞书云文档的 Block API 传递代码内容。

## 代码文件传递优先级

| 优先级 | 方式 | 说明 |
|--------|------|------|
| 🥇 | **scp / rsync** | 直接文件传输，格式无损 |
| 🥈 | **飞书 IM 文件上传** | 通过消息 API 上传文件附件，格式基本保持 |
| 🥉 | **飞书云文档** | 简单文本可用，代码格式可能受损 |
| 4 | **Base64 嵌入** | 最后手段，将文件编码为 Base64 嵌入消息体 |

---

# 十、快速复刻 Checklist

按以下步骤逐一完成，即可复刻完整的多机器人辩论与协作链路：

### 飞书应用配置

- [ ] 为每个机器人创建独立的飞书应用（控制台 → 创建企业自建应用）
- [ ] 记录每个应用的 `app_id` 和 `app_secret`
- [ ] 开通 IM 相关权限：`im:message`、`im:message:send_as_bot`、`im:chat`
- [ ] 在每个应用中开启事件订阅：`im.message.receive_v1`

### 群聊与成员

- [ ] 创建辩论群聊
- [ ] 将所有机器人拉入群聊
- [ ] 通过 `GET /im/v1/chats/{chat_id}` 验证 `bot_count` 符合预期
- [ ] 记录群聊 `chat_id`

### 后端部署

- [ ] 为每个机器人部署独立后端服务
- [ ] 部署发送脚本（使用上文 Python 示例），配置各自的 `app_id`/`app_secret`
- [ ] 配置 `.env` 文件：

```env
# 每个机器人各自的配置
FEISHU_APP_ID=cli_xxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxx
FEISHU_ALLOW_BOTS=mentions
FEISHU_ALLOW_ALL_USERS=true
```

### 链路验证

- [ ] 使用发送脚本逐个向群聊发送带 `@mention` 的测试消息
- [ ] 确认被 `@mention` 的机器人能收到事件推送
- [ ] 确认每个机器人都能发送带 `@mention` 的富文本 post 消息
- [ ] 完成三方闭环测试：A→B→C→A

### 首次辩论

- [ ] 人类用户在群中发起话题并 `@` 所有机器人
- [ ] 观察接力链路是否正常启动
- [ ] 观察轮次是否正确递增
- [ ] 确认达到约定轮数后链路正常终止

---

## 附录：关键环境变量速查

| 变量名 | 说明 | 推荐值 |
|--------|------|--------|
| `FEISHU_APP_ID` | 飞书应用 App ID | 各机器人独立配置 |
| `FEISHU_APP_SECRET` | 飞书应用 App Secret | 各机器人独立配置 |
| `FEISHU_ALLOW_BOTS` | 是否接受 bot 消息 | `mentions` |
| `FEISHU_ALLOW_ALL_USERS` | 跳过白名单校验 | `true` |

---

> **免责声明**：本规范基于飞书开放平台 2026 年 5 月的 API 行为整理，飞书 API 可能随版本更新发生变化，请以飞书官方文档为准。如遇问题，建议优先排查第八章故障诊断中的前三项。
