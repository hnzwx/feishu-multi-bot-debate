#!/usr/bin/env python3
"""
飞书多机器人辩论 - 富文本消息发送脚本
用于在群聊中发送包含 @mention 的 post 消息，触发接力链路。

使用方式:
  python feishu_debate_send.py --title "【第1轮·小信】" --content "正文内容" --mention ou_xxx --mention-name 小星

环境变量:
  FEISHU_APP_ID       - 飞书应用 App ID
  FEISHU_APP_SECRET   - 飞书应用 App Secret
  FEISHU_CHAT_ID      - 辩论群 chat_id
"""

import os
import json
import argparse
import requests

# ============ 配置区 ============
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


# ============ CLI 入口 ============
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="飞书多机器人辩论消息发送")
    parser.add_argument("--title", required=True, help="消息标题，如 【第1轮·小信】")
    parser.add_argument("--content", required=True, help="正文内容")
    parser.add_argument("--mention", default=None, help="目标机器人 open_id（不传则不 @，用于结束陈词）")
    parser.add_argument("--mention-name", default=None, help="@mention 显示名称")
    parser.add_argument("--chat-id", default=None, help="覆盖 FEISHU_CHAT_ID")
    args = parser.parse_args()

    chat_id = args.chat_id or CHAT_ID
    
    # 1. 获取 token
    token = get_tenant_access_token(APP_ID, APP_SECRET)
    print(f"Token 获取成功: {token[:20]}...")
    
    # 2. 发送消息
    result = send_debate_message(
        token=token,
        chat_id=chat_id,
        title=args.title,
        content_text=args.content,
        mention_open_id=args.mention,
        mention_name=args.mention_name
    )
    print(f"发送结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
