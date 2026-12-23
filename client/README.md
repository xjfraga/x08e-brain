# 旁路客户端骨架（未上机验证）

读原生 ASR 最终结果（logcat），本地规则路由：
天气/时间/家居/音乐/闹钟走原生小爱，其余走 LLM
（豆包主力关思考、DeepSeek 备选，OpenAI 兼容接口），
原生 TTS 播报接口为占位，待 root 后实机校准。

## 部署到 /data（root ADB 通了以后）

1. 复制配置：`cp ../config.example.json config.json`，填入自己的 key
   （config.json 已被 .gitignore 挡住，永不入库）。
2. 推到音箱：`adb push bypass_client.py config.json /data/xiaoai-brain/`
3. 音箱需有 Python 或打包为单文件可执行（待实机确认；
   LX04 先例是约 7.4MB 的 /data 客户端）。
4. 先校准 ASR 正则：`adb shell logcat` 喊一句话，
   找到原生 ASR 最终结果那行，把正则写进 config.json 的 `asr_pattern`。
5. 校准 TTS 与静音门：确认原生 TTS 调用方式与主播放静音方式，
   替换 `speak_native_tts` / `mute_native_playback` 占位。
6. 开机自启：boot hook 拉起，崩溃自动重启（待实机方案）。
7. 验收：开放问题语音答出、天气/家居/音乐仍走原生、
   物理重启后再问一遍。脚本日志不算验收，听见回答才算。

## 本地自测

`python bypass_client.py --test` 只测路由，不调 LLM。
