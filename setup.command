#!/usr/bin/env bash
# 读经小羊 · Mac 一键安装器。双击即可运行(下载来的首次需右键→打开,过 Gatekeeper)。
# 幂等:已完成的步骤自动跳过,失败后修好可直接重跑续上。
# 装:Ollama + 模型(qwen2.5:7b, bge-m3) + Python 依赖 + 全本索引;语音输入为选装。
#   自检(只报状态、不改任何东西):  ./setup.command --check
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

QWEN="qwen2.5:7b"
EMBED="bge-m3"
VENV="$HERE/.venv"
PY="$VENV/bin/python"
PIP="$VENV/bin/pip"
WHISPER_MODEL_URL="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin"

say(){ printf "\n\033[1m%s\033[0m\n" "$*"; }
ok(){ printf "  \033[32m✓\033[0m %s\n" "$*"; }
warn(){ printf "  \033[33m!\033[0m %s\n" "$*"; }
die(){ printf "\n\033[31m✗ %s\033[0m\n" "$*"; exit 1; }

ollama_up(){ curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1; }
# 快照一次模型清单再比对:`ollama list` 被连续快调时偶发返回空,逐次重调会误报"未拉"。
OLLAMA_LIST=""
snapshot_models(){ OLLAMA_LIST="$(ollama list 2>/dev/null || true)"; }
have_model(){ printf '%s\n' "${OLLAMA_LIST:-}" | grep -q "$1"; }

# ---------- --check:只报状态,不改动任何东西(供自测/排障)----------
if [ "${1:-}" = "--check" ]; then
  say "读经小羊 安装自检(--check,不改动任何东西)"
  snapshot_models
  command -v python3 >/dev/null && ok "python3: $(python3 -V 2>&1)" || warn "缺 python3"
  command -v ollama >/dev/null && ok "ollama 已装" || warn "ollama 未装"
  ollama_up && ok "ollama 服务在跑" || warn "ollama 服务未跑"
  have_model "$QWEN" && ok "模型 $QWEN 已拉" || warn "模型 $QWEN 未拉"
  have_model "$EMBED" && ok "模型 $EMBED 已拉" || warn "模型 $EMBED 未拉"
  [ -x "$PY" ] && ok "venv 就绪" || warn "venv 未建"
  [ -f "$HERE/data/bible.json" ] && ok "经文已合并(bible.json)" || warn "bible.json 未生成"
  [ -f "$HERE/data/cuv_emb.npy" ] && ok "索引已建" || warn "索引未建"
  command -v sox >/dev/null && ok "sox 已装(语音输入)" || warn "sox 未装(语音输入选装)"
  command -v whisper-cli >/dev/null && ok "whisper-cli 已装(语音输入)" || warn "whisper-cli 未装(选装)"
  [ -f "$HERE/data/models/ggml-small.bin" ] && ok "whisper 模型已下" || warn "whisper 模型未下(选装)"
  echo; exit 0
fi

# ---------- 0. 平台 ----------
say "读经小羊 · Mac 安装器"
[ "$(uname)" = "Darwin" ] || die "本安装器仅支持 macOS。"
command -v python3 >/dev/null || die "缺 python3。先装 Xcode 命令行工具: xcode-select --install (或从 python.org 装 Python 3),再重跑。"
ok "python3: $(python3 -V 2>&1)"

# ---------- 1. Ollama ----------
if command -v ollama >/dev/null; then
  ok "Ollama 已装"
else
  say "安装 Ollama(本地大模型运行时)…"
  if command -v brew >/dev/null; then
    brew install ollama || die "brew 装 Ollama 失败。请手动从 https://ollama.com/download 安装后重跑。"
    ok "Ollama 已装"
  else
    say "自动下载 Ollama 安装包…"
    DMG="$(mktemp -d)/Ollama.dmg"
    if curl -fL --progress-bar -o "$DMG" "https://ollama.com/download/Ollama.dmg" && [ -s "$DMG" ]; then
      open "$DMG"   # 挂载 dmg,弹出"把 Ollama 拖进应用程序"的窗口
      warn "已下好并打开安装器:把 Ollama 拖入"应用程序",再**启动它一次**(它会装好 ollama 命令)。"
    else
      open "https://ollama.com/download" 2>/dev/null || true
      warn "自动下载失败,已改为打开下载页,请手动下载安装。"
    fi
    read -r -p "  装好并启动过 Ollama 后按回车继续…" _
    command -v ollama >/dev/null || die "仍未检测到 ollama 命令。装好后重跑本脚本。"
    ok "Ollama 已装"
  fi
fi

# ---------- 2. 起 Ollama 服务 ----------
if ollama_up; then
  ok "Ollama 服务在跑"
else
  say "启动 Ollama 服务…"
  ("$(command -v ollama)" serve >/dev/null 2>&1 &)
  for _ in $(seq 1 30); do ollama_up && break; sleep 1; done
  ollama_up && ok "Ollama 服务已起" || die "Ollama 服务起不来。手动运行 ollama serve 再重跑。"
fi

# ---------- 3. 拉模型 ----------
snapshot_models
for m in "$QWEN" "$EMBED"; do
  if have_model "$m"; then
    ok "模型 $m 已拉"
  else
    say "拉取模型 $m(较大,请耐心;国内慢就开代理)…"
    ollama pull "$m" || die "拉取 $m 失败(检查网络/代理)后重跑。"
    ok "模型 $m 就绪"
  fi
done

# ---------- 4. Python 环境 ----------
if [ -x "$PY" ]; then
  ok "venv 已就绪"
else
  say "创建 Python 虚拟环境…"
  python3 -m venv "$VENV" || die "建 venv 失败。"
  ok "venv 已建"
fi
say "安装 Python 依赖…"
"$PIP" install -q --upgrade pip >/dev/null 2>&1 || true
"$PIP" install -q -r "$HERE/requirements.txt" || die "pip 装依赖失败(检查网络/代理)。"
ok "依赖已装(numpy / websockets / edge-tts)"

# ---------- 5. 经文 + 索引 ----------
if [ -f "$HERE/data/bible.json" ]; then
  ok "经文已合并"
else
  say "合并经文数据(和合本 + WEB)…"
  "$PY" "$HERE/prep_data.py" || die "prep_data.py 失败。"
  ok "经文已合并"
fi
if [ -f "$HERE/data/cuv_emb.npy" ]; then
  ok "索引已建"
else
  say "首次建全本索引(embedding,几分钟,之后秒开)…"
  "$PY" -c "from scripturelamb import index; index.build_index()" \
    || die "建索引失败(确认 Ollama 在跑且 bge-m3 已拉)后重跑。"
  ok "索引已建"
fi

# ---------- 6. 语音输入(选装)----------
say "语音输入(可对它说话)需要 sox + whisper.cpp,属选装;不装也能打字聊天、它也会出声。"
read -r -p "  现在装语音输入吗?[y/N] " ans
case "${ans:-N}" in
  y|Y)
    if command -v brew >/dev/null; then
      brew install sox whisper-cpp || warn "brew 装 sox/whisper-cpp 失败,语音输入先跳过(基础版仍可用)。"
      MODELDIR="$HERE/data/models"; mkdir -p "$MODELDIR"
      if [ ! -f "$MODELDIR/ggml-small.bin" ]; then
        say "下载 whisper small 模型(~466MB)…"
        curl -L -o "$MODELDIR/ggml-small.bin" "$WHISPER_MODEL_URL" \
          || warn "whisper 模型下载失败,语音输入先跳过。"
      fi
      if command -v whisper-cli >/dev/null && [ -f "$MODELDIR/ggml-small.bin" ]; then
        ok "语音输入已装"
      else
        warn "语音输入未完全就绪(基础版可用);补齐 whisper-cli + ggml-small.bin 后即启用。"
      fi
    else
      warn "未检测到 Homebrew,跳过语音输入。装 Homebrew 后重跑本脚本可补装。"
    fi
    ;;
  *)
    ok "跳过语音输入(打字聊天 + 它出声,照常可用)。"
    ;;
esac

# ---------- 完成 ----------
touch "$HERE/.setup_done"
say "✅ 安装完成!"
printf "  双击 \033[1m启动读经小羊.command\033[0m 开始;或命令行运行:\n    %s run.py\n\n" "$PY"
