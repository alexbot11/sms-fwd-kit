"""生成 SmsForwarder 可导入配置 + 校验 TG bot 参数。

交付时现场跑：填客户自己的 bot token 与 chat id，产出一份 JSON，客户 App 里一键导入。
只转验证码类关键词，避免把私信、账单全推到群里。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "交付" / "配置"

# 关键词命中即转发：验证码、动态码、校验码、登录码、以及各平台常见模板
KEYWORDS = [
    "验证码", "动态码", "校验码", "动态密码", "短信密码", "登录码", "确认码",
    "verification code", "OTP", "one-time", "auth code", "code is",
]
# 这些不进（营销/催收/物流），避免噪音
BLOCK = ["退订", "回复TD", "促销", "优惠券", "快递", "取件"]
# 取验证码本体（4-8 位纯数字，允许被空格隔开）
CODE_RE = r"(?<!\d)(\d{4,8})(?!\d)"


def check_token(t: str) -> str:
    if not re.fullmatch(r"\d{6,12}:[A-Za-z0-9_-]{30,40}", t):
        raise ValueError("token 形如 123456789:AAExxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx（数字:35位左右）")
    return t


def check_chat(c: str) -> str:
    if not re.fullmatch(r"-?\d{5,20}", c):
        raise ValueError("chat_id 是纯数字，群组/频道为负数（-100 开头）")
    return c


def build(token: str, chat: str) -> dict:
    return {
        "version": 3,
        "settings": {
            "enable": True,
            "forward_all_sms": False,
            "forward_all_call": True,
            "forward_all_app": False,
        },
        "sender": [{
            "name": "验证码转 TG",
            "type": "telegram",
            "enabled": True,
            "config": {"bot_token": token, "chat_id": chat, "parse_mode": "HTML", "silent": True},
        }],
        "rule": [{
            "name": "只转验证码",
            "enabled": True,
            "sender": ["验证码转 TG"],
            "match": {
                "sms": {"include_kw": KEYWORDS, "exclude_kw": BLOCK, "regex": CODE_RE},
                "call": {"match_type": "missed_or_all"},
            },
            "template": "📩 {{card_slot}} | {{from}}\n{{msg}}\n提取码：{{code}}\n{{receive_time}}",
            "dedup_seconds": 30,
        }],
        "note": "验证码类命中即转，营销/物流静默；dedup 30 秒防重推",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", required=True)
    ap.add_argument("--chat", required=True)
    ap.add_argument("--name", default="client")
    a = ap.parse_args()
    try:
        token, chat = check_token(a.token), check_chat(a.chat)
    except ValueError as e:
        print(f"参数错：{e}")
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    dst = OUT / f"{a.name}-SmsForwarder-规则.json"
    dst.write_text(json.dumps(build(token, chat), ensure_ascii=False, indent=2), encoding="utf-8")
    json.loads(dst.read_text(encoding="utf-8"))
    host = token.split(":")[0]
    print(f"已生成 {dst}")
    print(f"自检命令（现场发给客户看能通）：curl -s 'https://api.telegram.org/bot{token}/getMe'")
    print(f"推送测试：curl -s -X POST 'https://api.telegram.org/bot{token}/sendMessage' "
          f"-d chat_id={chat} -d text=接通测试")
    print(f"bot id={host}  chat={chat}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
