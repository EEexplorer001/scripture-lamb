# 命令可靠性 · 活跃度均匀 · 动作/声音解耦 · 设计

> 日期:2026-08-30 · 状态:实现中 · 分层解耦 + TDD

验收发现四个真 bug,根因与修法如下。

## Bug 1:活跃度"先死一阵再狂暴"(不均匀)

**根因**:`server.idle_loop` 每轮先按**当前**活跃度算一个睡眠时长再睡整段。活跃度 0.3 时
`scale_interval(180,0.3)≈126s` → `sleep(uniform(50,126))`。用户中途把活跃度拖到 1,循环仍睡在那
100 多秒里、不重读活跃度 → 干等一两分钟(死),睡醒才按新值狂发(爆)。

**修法**:idle_loop 改**小步轮询**——每 ~1s 醒一次、重算 `eff_threshold/eff_cooldown`,由
`tick` 的 cooldown 自然节流。活跃度一改,~1s 内生效,发放均匀,不再先死后爆。

## Bug 2 & 3:命令喷一堆 / 又完全不做(靠 7B 工具调用不可靠)

**根因**:"做个动作/发个声音"走 LLM 工具调用。模型一高兴一轮吐十几个 `do_gesture` → 喷 14 个;
下一次干脆不调工具、把命令当闲聊答("好的我来做个鼓励的动作…"废话)。

**修法**:显式命令改**确定性意图识别**(`command_intent.py`),不再赌模型:
- `detect(text)` → 恰好一个 `{"kind":"gesture",...}` 或 `{"kind":"sound",...}`(复用
  `commands.run_command` 归一化);中文词→enum(点头→nod、开心→joyful…),泛指"做个动作"随机取一个手势。
- 纯命令(`is_pure`)→ 回一句极简 `好~`,**不跑模型**(杜绝废话 + 保证简短);命令混在长句里→
  照常让模型答,但动作/声音仍**必定**触发一次。
- `app._chat_with_tools` **移除**命令工具,只留 `web_search`(它才真需要模型判断)。

## Bug 4:动作与声音耦合、页面看不出解耦

**根因**:`body_server` 对**每个** `origin=proactive` 的动作都顺带合成播一个声音 →
主动一动必带响、俩永远绑一起;且该声音在页面只闪情绪、不记日志,所以"看不出"。

**修法**:把"声音"提升为**独立的主动档**(proactive tier),与"动作"并列:
- `proactive.py` 新增 `_SOUND` 档 + `sound_semantic`;`_weighted` 三分(动作/声音/说话)。
- `server.send_proactive`:`tier=="sound"` → 发 `protocol.sound(emo, origin="proactive")`;
  `tier=="gesture"` → 只发 action(**不再**带声音)。
- `body_server`:删掉"动作即播声音";`sound` 下行照常播放并转浏览器。
- 页面:动作记 `🐑 动作:…`、声音记 `🐑 声音:…`(已有),解耦一眼可见。

## 测试

`command_intent`(词→意图、pure 判定)纯逻辑 TDD;`_weighted` 分布/tier 更新;活跃度 loop 靠
`scale_interval` + `tick` 既有测试覆盖 + 真机验;回归全绿不破。
