#!/usr/bin/env python3
"""X08E bypass client skeleton.

Reads native XiaoAI ASR final results from logcat, routes by local rules:
weather/time/home/music/alarm -> native (do nothing), else -> LLM.
LLM: Doubao (thinking disabled) primary, DeepSeek fallback, OpenAI-compatible.
Speech out: native TTS placeholder (fill in after root ADB verification).

Status: skeleton, unverified on device. ASR log regex is configurable
placeholder; must be calibrated against real logcat after root.
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "config.json")

NATIVE_KEYWORDS = [
    "天气", "几点", "时间", "日期", "闹钟", "提醒我",
    "开灯", "关灯", "灯关", "灯开", "空调", "窗帘", "播放", "放首歌",
    "音量", "大声", "小声", "暂停", "下一首",
]

# Placeholder: calibrate on real device logcat. Captures ASR final text.
DEFAULT_ASR_PATTERN = r"(?:asr|ASR|recognize).*?(?:result|final)[^\"]*\"([^\"]{1,200})\""


def load_config():
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def route(text):
    """Return 'native' or 'llm'."""
    for kw in NATIVE_KEYWORDS:
        if kw in text:
            return "native"
    return "llm"


def call_llm(cfg, provider, text):
    body = {
        "model": provider["model"],
        "messages": [
            {"role": "system", "content": "你是家里的语音助手，回答简短口语化，不超过180字。"},
            {"role": "user", "content": text},
        ],
        "stream": False,
    }
    if provider.get("thinking") == "disabled":
        body["thinking"] = {"type": "disabled"}
    req = urllib.request.Request(
        provider["base_url"].rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + provider["api_key"],
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    return data["choices"][0]["message"]["content"].strip()


def ask_llm(cfg, text):
    last_err = None
    for key in ("primary", "fallback"):
        provider = cfg.get(key)
        if not provider or provider.get("api_key", "").startswith("<"):
            continue
        try:
            return call_llm(cfg, provider, text)
        except Exception as e:  # noqa: BLE001 - fallback chain
            last_err = e
            print(f"[llm] {key} failed: {e}", file=sys.stderr)
    raise RuntimeError(f"all providers failed: {last_err}")


def speak_native_tts(text):
    """Placeholder: hook native XiaoAI TTS after root verification.

    Candidates to verify on device: broadcast intent to native TTS service,
    or local HTTP endpoint if present. Until then, print only.
    """
    print(f"[tts-placeholder] {text}")


def mute_native_playback(on=True):
    """Placeholder: temporarily mute main playback to stop native抢答."""
    print(f"[mute-placeholder] {'on' if on else 'off'}")


def handle(text, cfg):
    if route(text) == "native":
        print(f"[route] native: {text}")
        return
    print(f"[route] llm: {text}")
    mute_native_playback(True)
    try:
        answer = ask_llm(cfg, text)[: cfg.get("answer_max_chars", 180)]
    finally:
        mute_native_playback(False)
    speak_native_tts(answer)


def main():
    cfg = load_config()
    pattern = re.compile(cfg.get("asr_pattern", DEFAULT_ASR_PATTERN))
    if "--test" in sys.argv:
        for sample in ["今天天气怎么样", "讲讲黑洞是什么", "把客厅灯关了"]:
            print(sample, "->", route(sample))
        return
    proc = subprocess.Popen(
        ["logcat", "-v", "brief"], stdout=subprocess.PIPE, text=True,
        encoding="utf-8", errors="ignore",
    )
    last_text, last_ts = None, 0.0
    for line in proc.stdout:
        m = pattern.search(line)
        if not m:
            continue
        text = m.group(1).strip()
        now = time.time()
        if not text or (text == last_text and now - last_ts < 3):
            continue
        last_text, last_ts = text, now
        try:
            handle(text, cfg)
        except Exception as e:  # noqa: BLE001 - never crash the loop
            print(f"[error] {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
