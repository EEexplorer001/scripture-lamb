# 流式输出 · 设计(#7 文字流式,缓解 #8 慢)

> 日期:2026-08-28 · 状态:待评审 · 分层解耦。
> **范围**:流式**输出**(LLM token 边生成边上屏)。流式**输入**(#6 STT)因 whisper-cli 是整段批处理,
> 需 whisper-stream/分块,属**独立后续**,本轮不做(诚实标注)。#5 播放卡顿:say_done 仍整段播,
> 本轮不必然解决,留观察(可能随将来逐句 TTS 改善)。

## 目标

回复**逐字出现**(而非等几秒整段蹦出),大幅降低感知延迟。

## 分层

- `client.chat_stream(messages)`:Ollama `stream:true`,生成器 yield 文本增量(纯 L0)。
- `protocol`:新增 `say_delta(text)`(增量)、`say_done(text,audio,refs)`(收尾:全文+音频+经文)。
- `app.answer_stream(query,...)`:路由/检索(同步)后 → 返回 `(mode, hits, token_gen)`。
  工具路径(world_sense/voice_commands 开)**不流式**,`token_gen=iter([整段])`(一次给出)。
- `orchestrator.iter_inbound(msg,E,verses,ctx)`:**同步生成器**,yield thinking → (audio 先 heard) → say_delta* → action → say_done → 指令下行 → idle;顺带记忆入库、情绪、tts。
- `server`:被动路径对 user_text/audio 走**线程→队列桥**(阻塞生成器在线程跑,`call_soon_threadsafe` 推 asyncio.Queue,主循环读并 `send_msgs`);其余(hello/touch)仍 `handle_inbound`。busy 全程保持(主动仍被抑制)。
- 身体/前端:`say_delta` 增量渲染(浏览器追加到"正在说"的气泡;mock_body 终端不换行续打);`say_done` 收尾(附经文;身体播 audio)。body_server 转浏览器时 say_done **去 audio**(Python 放)。

## 兼容

`handle_inbound`(整段返回)保留不删(测试/简单客户端仍可用);新增 `iter_inbound` 流式路径并行。

## 测试

- client.chat_stream:打桩流式行 → yield 增量、遇 done 停。
- protocol:say_delta/say_done 结构。
- app.answer_stream:打桩 chat_stream → (mode,hits,gen);工具开 → iter([整段])。
- orchestrator.iter_inbound:打桩 answer_stream → 序列 thinking/say_delta*/action/say_done/idle;audio 先 heard。
- server:集成——发 user_text,收到 say_delta… say_done 序列(打桩 answer_stream 避免真 LLM)。
- 回归:202 单测不回归;handle_inbound 老路径保留。
