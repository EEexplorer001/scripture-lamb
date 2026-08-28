# 批次1 快修组 · 设计(#2 / #4 / #10)

> 对着 `docs/ARCHITECTURE.md` 分层走。日期:2026-08-28 · 状态:待评审
> 三个独立快修,立竿见影;各归各层,互不耦合。

## #10 回答随机性(L0 client)

**问题**:同问题每次答几乎一样。**根因**:`client.chat/chat_full` 只传了 `num_ctx`,没设采样参数。
**方案**:加 `TEMPERATURE`(默认 0.9)、`TOP_P`(默认 0.95)env,注入 Ollama `options`;**不设固定 seed**(每次随机)。
- 层:纯 L0,不动上层。测:chat/chat_full 的 payload.options 带 temperature/top_p。

## #2 麦克风开关 + 音频输出开关(B0 body_server + 前端)

**问题**:需要页面上随时开关麦克风采集 / 扬声器输出。**边界**:这是**身体控制**,不涉大脑。
**方案**:
- body_server 持两个运行时标志 `mic_on`(默认真)、`audio_on`(默认真)。
  - `mic_on` 关:采集包装器直接跳过(不录),`listen_loop` 空转。
  - `audio_on` 关:`play_muted` 跳过真实播放(仍走半双工静音时序,只是不出声)。
- 协议(浏览器→body,**新增 control**):`{"type":"control","key":"mic"|"audio","on":bool}`。
- 前端:底部两个开关(🎤 / 🔊),点按 toggle + 发 control + 高亮反映状态。
- 层:身体侧 body_server(不动 body/ 纯逻辑,不动大脑);前端加控件。

## #4 思考提示(前端)

**问题**:思考时右侧无提示。**方案**:收到 `state:thinking` → 聊天区显示"正在思考中…"占位气泡(点点动画);
收到 `say`(或 `state:idle`)→ 移除该占位。纯前端,不动后端。

## 不做(留后续批次)

运行时改活跃度/主动说话/世界模式(#1)、语音控制解耦(#9)、流式(#6/7/8)、动画精修(#3)、播放卡顿(#5)。

## 测试 / 验收

- #10:单测 chat/chat_full 传采样参数;真机观察同问多次答不同。
- #2:headless ws 发 control 验标志切换生效(mic 关不再上行 audio、audio 关不出声);前端按钮人眼验。
- #4:人眼验(思考时出"思考中…",答到即换)。
- 回归:191 单测不回归。
