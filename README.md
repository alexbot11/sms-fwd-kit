# sms-fwd-kit

Generate a ready-to-import [SmsForwarder](https://github.com/pppscn/SmsForwarder) config that
forwards **only verification-code SMS** to a Telegram chat, plus the ROM keep-alive checklist
vendors keep getting wrong.

## Why

SmsForwarder is free and its README is good, but 90% of failures are not the app: MIUI's
"verification code protection", EMUI app-launch management and ColorOS battery policy silently
kill the service. This kit ships the config and the checklist together.

## Generate a config

```bash
python gen_config.py --token <bot_token> --chat <chat_id> --name client
```

Validates the token/chat shape, then writes JSON with:
- include keywords (`验证码`, `verification code`, `OTP`, …)
- exclude keywords (marketing, courier, unsubscribe)
- a 4-8 digit code extractor
- 30s dedupe

Then import it in the app and walk the keep-alive checklist per ROM.

## Sanity check

```bash
curl -s "https://api.telegram.org/bot<token>/getMe"
curl -s -X POST "https://api.telegram.org/bot<token>/sendMessage" -d chat_id=<chat> -d text=test
```

## Note

The regex is intentionally narrow: forwarding every SMS to a chat makes the chat useless within a day.
