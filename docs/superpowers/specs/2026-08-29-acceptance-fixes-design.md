# 验收11问修复 · 设计

> 日期:2026-08-29 · 状态:待评审 · 分层解耦 + TDD。四组。

## 第1组 交互/状态机(#6/#7/#8/#9)

- **#8 whisper 幻觉 + 静音误触发**:
  - `stt._is_hallucination(text)`:命中"字幕/谢谢观看/点赞/订阅/明镜…"等 YouTube 字幕套话 → 判幻觉;`transcribe` 命中即返回 ""。
  - `body/audio`:VAD_START 默认 2%→**4%**(更钝,少误触);录音**最小时长门**(<~0.35s 视作无效 → None)。
- **#6 mic 关不清 listening / 卡死**:
  - `body/listen.listen_loop` 加 `on_discard`:一轮录音已发过 listening、却没成句(被打断/太短)→ 回调清 listening。
  - body_server:mic 关(control)→ 立即广播 listening:off;record 包装器 mic 关即跳过。
- **#7 thinking/speaking 期间闸住麦(状态半双工)+ 防乱序**:
  - body 持 `brain_busy`:收到 state("thinking") 或自己发出输入 → True;收到 state("idle") → False。
  - record 包装器:`mic 关 or brain_busy or 半双工静音` → 不采集。→ 思考/说话时不听,消除排队乱序。
- **#9 thinking 稳**:前端 thinking 在 state:thinking 显示,首个 say_delta/say/say_done/idle 即隐;逻辑收紧。

## 第2组 指令与啰嗦(#1/#2/#3)

- **#3 输出长度可调 + 太啰嗦**:`client` 加 `NUM_PREDICT`(options.num_predict,默认 ~220);prompts 收紧"简短、别铺陈、别无关引经"。UI 滑块"回复长度"。
- **#2 温度设置**:`config` 加 temperature;client 运行时可改;UI 滑块。
- **#1 动作纯化**:指令工具描述加"执行后只极简致意或不说";配合 #3 短输出。

## 第3组 世界搜索正确性(#10/#11)

- **#10 禁编造工具过程**:prompt 强约束"只据我给你的 web_search 结果作答;**禁**输出'再次调用/稍等我回来/[查询结果]'之类;没结果就直说没查到"。
- **#11 不乱塞经文**:factual/世界查询/专业类**不追加经文**;只在信仰/安慰语境相关时引用。prompt + 路由收紧。

## 第4组 可见/可观测(#4/#5)

- **#4 手势可见**:前端把 gesture(nod/tilt/lean_in/perk_up/gentle_sway/look_up/settle)→ 一次性头部动画(点头/歪头/凑近…),看得出在做什么。
- **#5 动作/声音日志**:动作(尤其 origin=command)+ sound 下行 → 聊天区记一条小灰日志("🐑 动作:点头 / 声音:开心")。

## 配置汇总(config 上行新增)

`temperature` / `max_len`(num_predict);已有 activity/allow_speech/world_sense/voice_commands。

## 测试

各组纯逻辑 TDD(幻觉判定、on_discard 流、gesture 名映射);body/前端状态机由 headless + 真机验。回归 208 单测不破。
