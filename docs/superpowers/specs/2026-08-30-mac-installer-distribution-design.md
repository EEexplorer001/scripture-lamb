# Mac 一键安装器 / 启动器(分发第一步)· 设计

> 日期:2026-08-30 · 状态:待评审 · 分发的第一步:把本地运行时一键装好,不是 App Store 应用。

## 背景与定位

软件已在开发机稳定跑通(大脑 Ollama + 身体/脸)。现在做分发。参考 Reachy Mini:它的
"一键安装"装的是**行为 app**,叠在一台**出厂已装好运行时**的机器人上——真正难的"装本地 AI
运行时"是硬件出厂镜像替用户做的([reachy 商店](https://huggingface.co/blog/clem/reachymini-appstore))。
我们是纯软件、没硬件,所以**这一步就是替朋友把那套运行时装好**——相当于我们自己的
`reachy-mini-desktop-app`,而且这套装机逻辑将来**原样**就是 Pi/机器人出厂镜像要跑的,不白做。

**不上 App Store**:公证 + 沙盒与"拉起 ollama 子进程、下模型、开本地端口"根本冲突;业余项目也不值当。
走 **GitHub 分发 + 可双击的 `.command` 脚本**,面向半技术朋友(非"App Store 点一下")。

## 目标 / 非目标

目标:一个 Mac 用户 clone 仓库后,双击 `setup.command` 装好一切,再双击启动器就能用。
非目标(YAGNI,本版不做):菜单栏 GUI 管理器(v2)、自动更新、Windows/Linux 安装器、把行为做成可分发 app 商店。

## 现状事实(设计据此)

- Python 依赖仅:`numpy`、`websockets`、`edge-tts`(仓库无 requirements 文件 → 本设计新增)。
- `run.py` 已能一命令起大脑+身体,默认 `CHAT_MODEL=qwen2.5:7b`。
- 经文数据在库、版权干净:`data/zh_cuv_raw.json`(和合本,公有领域)、`data/web_bolls.json`(WEB)。
  生成物(`bible.json`/`cuv_meta.json`/`cuv_emb.npy`)被 gitignore,首启由 prep+build 自动重建。
- 语音**输入**才需原生依赖:`sox`(采音)+ `whisper-cli`(whisper.cpp)+ `data/models/ggml-small.bin`;
  缺失时 `stt.available()`/`audio.available()` 返 False,**优雅降级不崩**。TTS 走 `edge-tts`,
  离线/失败回退系统 `say`;`afplay` 是 macOS 自带。→ **基础装轻、语音选装**成立。

## 架构:两个可双击脚本 + requirements.txt

### 1. `setup.command`(安装器,幂等可重跑)

顺序,每步先检测已完成则跳过:

1. 前置:确认 macOS + `python3` 存在(缺 → 明确提示装 Xcode CLT / python.org,停)。
2. Ollama:`command -v ollama` 有则跳过;无则——有 Homebrew → `brew install ollama`;
   无 brew → 打开 https://ollama.com/download,提示拖入 Applications,回车重检(循环到装好)。
3. 起服务:`ollama serve` 未在跑则后台拉起(`pgrep`/探测 127.0.0.1:11434)。
4. 拉模型:`ollama pull qwen2.5:7b` + `ollama pull bge-m3`(约 6GB,ollama 自带进度)。
5. Python:`python3 -m venv .venv` + `.venv/bin/pip install -r requirements.txt`。
6. 建索引:跑一遍数据 prep + 全本 embedding(首次几分钟,缓存后秒开);失败可重跑。
7. 语音(选装,问 `y/N`,默认 N):`brew install sox`(无 brew 则跳并提示)、装 whisper.cpp
   取 `whisper-cli`、下 `ggml-small.bin` 到 `data/models/`。装失败不阻断——基础版照常可用。
8. 写 `.setup_done` 标记 + 打印"双击 启动读经小羊.command 开始"。

### 2. `启动读经小羊.command`(启动器,双击即用)

1. `cd` 到脚本所在仓库根。
2. 确保 `ollama serve` 在跑(同上探测,未起则起)。
3. `exec .venv/bin/python run.py`(run.py 已负责起大脑+身体、Ctrl+C 一起关)。
4. 稍等端口就绪后 `open http://127.0.0.1:8800`(默认浏览器打开脸)。

### 3. `requirements.txt`(新增)

`numpy` / `websockets` / `edge-tts`。锁不锁版本:先不锁(minimal),问题再收紧。

## 默认取值(已拍,可否决)

- 分发模型:`qwen2.5:7b` + `bge-m3`(≈6GB,16GB 内存 Mac 可跑)。
- 语音输入:**选装**;基础版 = 打字聊天 + 它出声。
- Mac 优先;脚本逻辑分层,Pi/Linux 换后端即可复用(喂将来硬件镜像)。
- 基础版**不需 Homebrew**(Ollama 官方下载即可);仅选装语音用到 brew。

## 分发方式

GitHub。README 增"给朋友"一节:`git clone … && cd scripture-lamb`,双击 `setup.command`。
可选:一条 `curl` bootstrap 脚本(clone+setup 二合一)。发一个 GitHub Release 便于取用。

## 错误处理与幂等

每步可重复运行(已装/已拉/已建则跳);任一步失败打印**这一步**的明确修复指引后退出,重跑续上。
语音选装失败绝不影响基础可用性。

## 测试

脚本以 `bash -n` 语法检查 + 关键探测函数(ollama 是否在跑、模型是否已拉、venv 是否就绪)可被
`--check` 干跑验证。真验:在一台**干净的**Mac(或新用户账户)从零跑一遍到能对话。
`run.py` 冒烟已有;安装器不改 Python 逻辑,回归不受影响。

## v2(不在本版)

菜单栏管理器(rumps 之类):状态/启动/停止/打开脸,一个进程常驻托盘——我们的
`reachy-mini-desktop-app` 对应物。基础脚本跑通、有真实用户后再做。
