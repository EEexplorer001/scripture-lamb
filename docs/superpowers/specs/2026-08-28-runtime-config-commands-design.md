# 批次2 · 设计(#1 运行时配置 + #9 语音控制解耦)

> 对着 `docs/ARCHITECTURE.md` 分层 + Reachy 调研([[reference_reachy_decision_no_rl]])。
> 日期:2026-08-28 · 状态:待评审 · **无 RL**,#9 走 LLM 工具调用 + 共享工具注册表。

## #1 运行时配置(活跃度 / 主动说话 / 世界模式,页面实时改)

现状:三者是启动 env,改不了。目标:页面控件 → 热更新,不重启。
- `world.py`:加运行时覆盖 `set_runtime(on)`;`enabled()` 优先返回运行时值、否则 env。→ 天气与 web_search 工具都随之开关(单用户进程级,够用)。
- `server.py`:每会话持可变 `cfg{activity, allow_speech}`;`idle_loop` 读 `cfg`(不再读捕获的定值);新增 `config` 上行 → 改 `cfg` + `ctx.allow_speech`(问候用)+ `world.set_runtime(world_sense)`。
- `body_server`:浏览器 `config` 透传给大脑(活跃度/主动说话/世界模式是大脑事;麦克风/音频仍是身体事=批次1)。
- 前端:活跃度滑块 + 主动说话开关 + 世界模式开关 → 发 `config`。

## #9 语音控制解耦(LLM 工具触发,动作/表情/声音各一等公民)

按 Reachy:**共享工具注册表 + LLM 按意图调用 + 确定性映射 + 与语音解耦**。
- 新 `brain/commands.py`:表达指令工具 + 分发。
  - `play_sound(name)`(enum=sound.names:情绪音/idle/attentive)、`do_gesture(gesture)`(enum=GESTURES)。
  - 工具描述强调**仅当用户明确要求做动作/发声时才调**(避免每句乱做,呼应"别机械")。
  - `run_command(name,args) -> {kind,...}`:纯映射成下行规格(sound / action)。
- `app._chat_with_tools`:工具集 = **指令工具(恒在)** + web_search(world_sense 开才加)。
  指令工具被调 → 追加到 `commands` 出参 + 回模型"已执行";web_search 仍是数据工具(回结果)。
  `answer(..., commands=None)` 出参透传(**返回仍是 3 元组,向后兼容**)。
- `orchestrator`:`cmds=[]` → `answer(...,commands=cmds)` → 回复消息后追加指令下行(`sound`/`action`,origin="command")。
- `protocol.py`:加 `sound(name, origin)` 下行。
- 身体(mock_body/body_server):收 `sound` → `play sound.synth(name)`;`action` 已支持。浏览器:`sound` 事件闪情绪。

## 解耦要点(呼应 Reachy 与你的要求)

动作/表情/声音 = 三条独立指令,**由输入触发**(LLM 从你的话选),彼此不绑定;回复仍不强制 blip(#批次1),只有你要求时才动/发声。

## 测试

- #1:world runtime 覆盖真值表;server 收 config 改 cfg(idle 读新值)、world_sense 生效;body_server 透传。
- #9:commands 工具映射(play_sound/do_gesture → 正确 command dict,非法名兜底);`_chat_with_tools` 打桩:模型调 play_sound → commands 收到 + 回复正常;orchestrator 把 commands 变 sound/action 下行;protocol.sound。
- 回归:192 单测 + 9 E2E 不回归;world_sense 关时行为如常。
