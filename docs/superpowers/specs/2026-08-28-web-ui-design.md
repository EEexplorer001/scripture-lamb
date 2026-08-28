# Web UI(小羊的脸)· 设计(M-前端 v1)

> 对着 `docs/ARCHITECTURE.md` §9 D 层(Web UI = 主力交付 + 兼身体 B1 屏幕脸)走。
> 日期:2026-08-28 · 状态:待评审

## 目标(一句话)

给到目前为止所有功能一个**直观的可视界面**:小羊的脸 + 聊天 + 状态 + 语音 + 主动/离线/世界感知,
一个本地网页就能测,替代命令行。这网页**同时就是架构里的"屏幕脸"(B1)**,将来上 Pi 复用。

## 已拍板

- 架构 = **浏览器=脸/显示 + Python body=身体枢纽**(100% 复用已写的 VAD/半双工/降级/声音/failover)。
- 脸风格 = **Vector 式屏幕脸**(会动的眼睛 + 随情绪的表情;倾听专注、说话嘴动)。
- 技术 = **纯 HTML/JS/CSS,零构建**(最轻,本就该当机器人脸)。

## 架构

```
大脑(ws://…:8799) ←→ Python body_server ←→ 浏览器(ws://…:8801)+ 静态页(http://…:8800)
                        └ 采麦/播音/半双工/降级/声音(全复用 body/)
```
- `tools/body_server.py`(由 mock_body 进化):
  - 保留全部身体逻辑:connector(连大脑+failover)、listener(sox VAD 免提)、play_muted(半双工)、
    LocalReflexBrain 降级、sound blip、idle noise。
  - **新增**:①给浏览器的本地 WebSocket(广播下行事件 + 收文字输入)②stdlib http.server 线程托管 `web/`。
  - **音频仍在 Python 采/播**(麦克风/扬声器是身体硬件);浏览器不碰音频。
- 事件流:
  - 大脑下行(state/action/say/heard/error,带 origin)→ Python 该播音的播音 → **广播给浏览器显示**。
  - 身体本地事件 → 也广播:`{type:"body",event:"listening"|"online"|"degraded"|"sound",…}`(脸/横幅用)。
  - 浏览器上行:`{type:"user_text",text}` → body 转大脑(或降级本地);(v1.1:控制旋钮)。

## 前端 `web/`(index.html + app.js + style.css)

- **脸**(SVG 小羊):一对眼睛(眨眼/看向/睁大)、嘴、耳朵、腮红。
  - 情绪 → CSS class:warm/joyful=微笑+腮红;curious/playful=睁大/歪头;comforting/concerned=柔和;
    reverent/calm/thoughtful=平静;attentive=专注(眼睁大、耳朵立)。
  - 状态 → class:idle(轻眨/呼吸)、listening(专注+👂)、thinking(看上、点点)、speaking(嘴动)。
- **聊天区**:用户气泡(打字/🎤语音)、小羊气泡(🧠回复/🐑主动),回复带经文 refs。
- **状态条**:当前 phase、在线/离线(🔌降级横幅)、(v1.1)世界搜索提示、开关状态。
- **输入**:文本框发送;语音免提由 Python 侧,页面显示 `👂在听`。

## 验证

- `body_server` 起来:curl 静态页 200;用一个 python ws 客户端连浏览器口,发一条假 `say`,确认被广播。
- 大脑连上/断开 → 浏览器收到 online/degraded 事件。
- **真人验收**:用户浏览器打开 → 说话/打字,看脸随情绪/状态动、聊天出、离线横幅、经文显示。(可视只能人眼确认。)

## 不做(YAGNI,v1)

- 世界搜索可视化提示、开关旋钮的页面控制 → v1.1。
- 记忆面板、历史检索 UI → 后续。
- 打包成桌面 app(Tauri/Electron)→ M4;v1 先浏览器打开。
- 精修美术/动画曲线 → 先简约有神,后续迭代。

## 验收

- 浏览器打开一个页面,能看到小羊的脸随对话有**情绪与状态**变化,聊天/经文/主动/离线都可见;
  语音免提照常(Python 采播)。命令行不再是唯一测试途径。
- 191 单测 + 9 E2E 不回归(纯新增前端 + body_server;不动大脑与 body 包逻辑)。
