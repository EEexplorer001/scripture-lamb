# 硬件 · 最小静态实体 BOM + 规格(阶段 B/D)· 设计

> 日期:2026-08-30 · 状态:待评审 · 分发之后进硬件的第一段:选型清单 + Pi 侧软件规格。

## 锁定的前提(用户 2026-08-30 拍板)

- **大脑在 Mac**:机器人身体(树莓派)经 WiFi 连 Mac 上的大脑(方案A,本就支持)。板载算力先不上。
- **先静态、只屏幕脸**:无电机、无机械。表情/动作都先在屏幕上呈现。
- 分阶段:先搭静态实体(D),满意了再谈语音上硬件(E)、动(F)、外壳(G)、镜像(H)。

## 四条独立通道 → 硬件子系统(用户强调:别糊在一起)

| 通道 | 是什么 | 协议 | 静态实体里落到哪 |
|---|---|---|---|
| 表情 emotion | 脸上情绪(眼/眉/嘴形) | `action.emotion` | **屏幕** |
| 动作 gesture | 点头/歪头/凑近… | `action.gesture` | **屏幕**(动画);将来(F)→ 电机 |
| 说话 speech | TTS 念的话(长音) | `say/say_delta/say_done` | **喇叭** |
| 小噪音 sound | 自己哼/叫的非语言小声(短促) | `sound` | **喇叭** |

要点:说话与小噪音**同一个喇叭、两个不同发生器**(半双工/AEC 要同时照顾长音与短 blip);表情与
动作现在都上屏但**是两回事**(上电机后 gesture 这条切到物理舵机,表情仍留屏幕)。大脑只发语义名,
body 端分发到对的子系统,四条各走各的、绝不合并。

## 关键事实:Pi 的活儿很轻(STT/TTS 在 Mac 大脑侧)

按 `ARCHITECTURE.md`:**STT(whisper)+ TTS(edge)在大脑(Mac)**;身体(Pi)只负责
麦克风采集(sox VAD 断句)+ 半双工 + 播放 + 渲染脸 + 跑 `body_server`。即:

- Pi **不跑大模型、不跑 whisper** → 选型无需强算力/大存储。
- 音频链在 `body/audio.py` 已按可插拔后端设计:`REC_BIN`(默认 sox,Linux 也有)、
  `PLAY_BIN`(默认 afplay → Pi 改 **aplay**)。TTS/sox-pitch 走 pip/apt 在 Linux 同样可用。
- 脸复用现成 `web/`:Pi 上用 **Chromium kiosk 全屏**指向 `http://localhost:8800`——"网页脸=机器人脸"落地。

结论:**Pi 4(2–4GB)即够**;Pi 5 只是让 Chromium 动画更顺。推荐 Pi 5/4GB 留裕量。

## BOM:最小静态实体(阶段 D)

价格为**约数**(美区参考;国内淘宝更便宜)。核心项打 ★。

| 件 | 选型 | 约价 | 为什么 |
|---|---|---|---|
| ★ 主板(身体) | Raspberry Pi 5 · 4GB | $60 | 跑 body_server + Chromium 脸 + 音频;无 LLM 故 4GB 足 |
| 散热 | Pi 5 官方主动散热 | $5 | Pi 5 偏热,长开必备 |
| ★ 电源 | 官方 27W USB-C PSU | $12 | Pi 5 要 5V/5A,劣质电源会欠压重启 |
| ★ 存储 | 64GB A2 microSD | $10 | 只存 OS+身体码(无模型),64G 足且够快 |
| ★ 屏幕(表情+动作动画) | 4–5" IPS(DSI 优先,免 HDMI 线累赘) | $25–40 | 复用现有矩形 SVG 脸;圆屏更像小生物但要重排版面,留到外壳阶段(G)再定 |
| ★ 喇叭(说话+小噪音) | 小型 USB 喇叭 | $10–15 | 即插即用,aplay/Pulse 直接认;音质升级留 E |
| 麦克风(听) | 基础 USB 麦 | $10 | D 阶段先能采音;远场/AEC 留 E 换麦阵列 |
| 线材/杂 | micro-HDMI→HDMI 或 DSI 排线、临时支架 | $10 | DSI 屏常自带排线 |
| **合计** | | **≈$145–170** | |

## 采购分批(可下单;国内价约数)

**先做 3D 仿真会帮你定"屏幕形状/尺寸、是否要动"** —— 所以按下面分两批,别把仿真能省的钱买错。

**第一批 · 现在就下单**(和形态无关、且 Pi 5 偶有缺货/发货慢,越早越好):
- Raspberry Pi 5 · 4GB —— 认正品代理(微雪 Waveshare / 矽递 Seeed / 官方授权店),约 ¥400–480。
- 官方 27W USB-C 电源(5V/5A)—— 约 ¥60。**必须这个规格**,普通 5V/3A 会欠压重启。
- Pi 5 官方 Active Cooler 主动散热 —— 约 ¥30。Pi 5 发热大,长开必装。
- microSD 64GB A2(SanDisk Extreme / 三星 EVO Plus,认 A2/U3)—— 约 ¥40。
- 小计 ≈ **¥530–610**。

**第二批 · 等仿真把"形状/是否动"定了再买**(国内发货 1–3 天,不误事):
- 脸屏:仿真定圆 vs 方 + 尺寸后再买;倾向 4–5" IPS DSI,想更像小生物可选圆形 DSI。¥120–260。
- 麦克风:D 阶段先便宜 USB 麦(¥30)即可;E 阶段要"听得清+不听见自己"再上 ReSpeaker 麦阵列(自带 AEC)。
- 喇叭:小 USB 喇叭(¥30–50)随时;E 阶段升级 I2S DAC + 3W 喇叭。
- 电机/结构件:等"是否动"在仿真里定了再买,现在别动。

## 升级路径(阶段 E:语音上硬件才真好用,不在 D)

- 麦克风 → **ReSpeaker 2-Mic/4-Mic HAT**(自带波束成形/AEC):直击"它听见自己说话/小噪音漏进麦"
  这个之前搁在 Pi 的半双工难题。
- 喇叭 → **I2S DAC(MAX98357A)+ 3W 小喇叭**:说话音质与小噪音音色都更实。

## Pi 侧软件规格(阶段 C:我做,大部分能先在 Mac 上验)

1. OS:Raspberry Pi OS 64-bit(Bookworm)。
2. 依赖:`apt install sox alsa-utils chromium-browser`;venv 装 `requirements.txt`(numpy/websockets/edge-tts)。
3. 音频后端:`PLAY_BIN=aplay`(afplay→aplay);`REC_BIN=sox` 保留(Linux 有);验证 VAD `silence` 效果在 ALSA 下同样断句。
4. 脸:Chromium kiosk 全屏 → `http://localhost:8800`(body_server 托管 `web/`)。
5. 大脑地址:`body_server.py ws://<Mac的IP>:8799`(方案A,WiFi 连 Mac 大脑)。
6. 开机自启:systemd 服务拉起 `ollama? 否`(大脑在 Mac)→ 只起 body_server + Chromium kiosk。
7. 四通道分发照旧:action(表情+动作动画)上屏、say/sound 两个流下喇叭——body 端已解耦,移植不改语义。

## 待定子决策(不阻塞 D)

- 屏幕**形状**(圆 vs 矩形):圆更像小生物但要重排脸;矩形零改动。→ 绑外壳阶段(G)再定,D 先用矩形验。
- 屏幕**尺寸/接口**(DSI vs HDMI):DSI 紧凑无线缆;HDMI 通用。→ D 用哪个都行,倾向 DSI。

## 我能立刻做 vs 需要你买件

- **现在就做(不花钱)**:阶段 C 的 Pi 侧移植(音频后端切换、kiosk 脚本、systemd 自启、brain-URL 配置),
  其中音频后端切换/脸渲染能在 Mac 上先验逻辑;并把这套做成将来 H 的 Pi 镜像雏形。
- **需要你买件后**:阶段 D 真机组装(按上表)、通电、连 Mac 大脑跑通第一个"桌上会看你能听能说的静态小羊"。

## 测试 / 验收

D 的验收判据(真机):Pi 上电 → 自动进 kiosk 脸 → 连上 Mac 大脑 → 打字/说话能答、脸随情绪+动作动、
说话与小噪音都从喇叭出且不互相打断(半双工)。软件回归:Pi 侧只切后端不改 Python 语义,现有单测不受影响。
