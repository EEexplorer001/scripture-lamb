// 读经小羊 前端:连身体枢纽的 WebSocket,把下行事件渲染成脸 + 聊天 + 状态。
// 音频(采麦/播放)在 Python 身体侧;这里只显示。脸的情绪/状态靠 #lamb 的 class 驱动。
const WS_PORT = 8801;
const lamb = document.getElementById("lamb");
const eyesEl = lamb.querySelector(".eyes");
const stateLabel = document.getElementById("state-label");
const chat = document.getElementById("chat");
const banner = document.getElementById("link-banner");
const form = document.getElementById("input-row");
const textInput = document.getElementById("text");

const EMOTIONS = ["warm", "joyful", "curious", "thoughtful", "comforting",
                  "reverent", "playful", "concerned", "calm", "attentive"];
const STATES = ["idle", "listening", "thinking", "speaking"];

const GESTURE_ANIM = ["nod", "tilt", "lean_in", "perk_up", "gentle_sway", "look_up", "settle"];
const GESTURE_LABEL = { nod: "点头", tilt: "歪头", lean_in: "凑近", perk_up: "竖起精神",
                        gentle_sway: "轻摆", look_up: "抬头", settle: "安定" };
function playGesture(g) {
  if (!g || !GESTURE_ANIM.includes(g)) return;
  const cls = "g-" + g;
  lamb.classList.remove(cls);
  void lamb.offsetWidth;                             // 触发重排,让动画能重复播放
  lamb.classList.add(cls);
  setTimeout(() => lamb.classList.remove(cls), 850);
}
function logLine(text) {
  const el = document.createElement("div");
  el.className = "logline";
  el.textContent = text;
  chat.appendChild(el);
  chat.scrollTop = chat.scrollHeight;
}

const EMO_LABEL = { warm: "温暖", joyful: "欢快", curious: "好奇", thoughtful: "沉思",
                    comforting: "安慰", reverent: "敬虔", playful: "顽皮", concerned: "关切",
                    calm: "平静", attentive: "专注" };
let curPhase = "idle", curEmotion = "calm";
function renderLabel() {                              // 状态 · 情绪 都写出来(#3 表情看得见)
  stateLabel.textContent = `${curPhase.toUpperCase()} · ${EMO_LABEL[curEmotion] || curEmotion}`;
}
function setEmotion(emo) {
  curEmotion = EMOTIONS.includes(emo) ? emo : "calm";
  EMOTIONS.forEach(e => lamb.classList.remove(e));
  lamb.classList.add(curEmotion);
  renderLabel();
}
function setState(phase) {
  curPhase = STATES.includes(phase) ? phase : "idle";
  STATES.forEach(s => lamb.classList.remove("state-" + s));
  lamb.classList.add("state-" + curPhase);
  renderLabel();
  eyesEl.style.transform = "";                       // 清掉扫视内联,让状态 CSS 的眼位生效
}
// speaking 是"正在放音"的瞬时态,结束后回落到 idle;单独跟踪避免和情绪打架
let speaking = false;
function setSpeaking(on) {
  speaking = on;
  if (on) setState("speaking");
  else setState("idle");
}

function bubble(text, who, opts = {}) {
  const b = document.createElement("div");
  b.className = "bubble " + (who === "you" ? "you" : "lamb");
  if (opts.origin === "proactive") b.classList.add("proactive");
  if (opts.origin === "local") b.classList.add("local");
  const label = who === "you" ? "你" + (opts.voice ? "(语音)" : "")
    : (opts.origin === "proactive" ? "🐑 小羊(主动)"
      : opts.origin === "local" ? "🐑 小羊(离线陪伴)" : "🐑 小羊");
  b.innerHTML = `<div class="who">${label}</div>` + escapeHtml(text);
  if (opts.refs && opts.refs.length) {
    const r = document.createElement("div");
    r.className = "refs";
    r.textContent = "📖 " + opts.refs.join("，");
    b.appendChild(r);
  }
  chat.appendChild(b);
  chat.scrollTop = chat.scrollHeight;
}
function escapeHtml(s) {
  return (s || "").replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
}

// #4 思考中占位气泡
let thinkingEl = null;
function showThinking() {
  if (thinkingEl) return;
  thinkingEl = document.createElement("div");
  thinkingEl.className = "bubble lamb thinking";
  thinkingEl.innerHTML = '正在思考中<span class="dots"><span>.</span><span>.</span><span>.</span></span>';
  chat.appendChild(thinkingEl);
  chat.scrollTop = chat.scrollHeight;
}
function hideThinking() {
  if (thinkingEl) { thinkingEl.remove(); thinkingEl = null; }
}

// 流式回复:逐段追加到同一个气泡(textContent 天然转义,安全)
let streamEl = null;
function appendStream(text) {
  if (!streamEl) {
    streamEl = document.createElement("div");
    streamEl.className = "bubble lamb";
    streamEl.innerHTML = '<div class="who">🐑 小羊</div><span class="stream-body"></span>';
    chat.appendChild(streamEl);
  }
  streamEl.querySelector(".stream-body").textContent += text;
  chat.scrollTop = chat.scrollHeight;
}
function finishStream(refs) {
  if (streamEl && refs && refs.length) {
    const r = document.createElement("div");
    r.className = "refs";
    r.textContent = "📖 " + refs.join("，");
    streamEl.appendChild(r);
  }
  streamEl = null;
}

function handle(msg) {
  switch (msg.type) {
    case "state":
      if (!speaking) setState(msg.phase);            // 说话中不被 idle/thinking 打断
      if (msg.phase === "thinking") showThinking();
      else if (msg.phase === "idle") hideThinking();
      break;
    case "action":
      setEmotion(msg.emotion);
      playGesture(msg.gesture);                      // 头部动画,看得出在做什么(#4)
      if (msg.gesture && msg.gesture !== "none")     // 动作日志(#5)
        logLine(`🐑 动作:${GESTURE_LABEL[msg.gesture] || msg.gesture}`);
      break;
    case "say":                                      // 主动/问候(整段)
      hideThinking();
      bubble(msg.text, "lamb", { origin: msg.origin, refs: msg.refs });
      break;
    case "say_delta":                                // 流式:逐字追加到"正在说"的气泡
      hideThinking();
      appendStream(msg.text);
      break;
    case "say_done":                                 // 流式收尾:定稿 + 经文
      finishStream(msg.refs);
      break;
    case "heard":
      bubble(msg.text, "you", { voice: true });
      setState("thinking"); showThinking();          // 语音识别后立刻进思考态(#9)
      break;
    case "sound":                                    // 命令/主动的小声音:脸闪对应情绪(声由身体放),与动作分开记
      setEmotion(msg.name);
      logLine(`🐑 声音:${EMO_LABEL[msg.name] || msg.name}`);   // 声音日志(#5),和"🐑 动作"各记各的,解耦可见
      break;
    case "error":
      bubble("⚠️ " + msg.message, "lamb");
      break;
    case "search":                                   // 正在联网搜索(#9,像 ChatGPT)
      logLine(`🔍 正在搜索:${msg.query}`);
      break;
    case "body":                                     // 身体本地事件
      if (msg.event === "link") {
        banner.classList.toggle("hidden", msg.online);
      } else if (msg.event === "listening") {
        setState(msg.on ? "listening" : "idle");
      } else if (msg.event === "speaking") {
        setSpeaking(msg.on);
      } else if (msg.event === "sound") {
        setEmotion(msg.emotion);                      // 小声音时闪一下对应情绪
      } else if (msg.event === "config") {
        setToggle(btnMic, "mic", msg.mic);
        setToggle(btnAudio, "audio", msg.audio);
      }
      break;
  }
}

// #2 麦克风 / 音频 开关(身体控制)
const btnMic = document.getElementById("btn-mic");
const btnAudio = document.getElementById("btn-audio");
function setToggle(btn, key, on) {
  btn.classList.toggle("on", on);
  btn.classList.toggle("off", !on);
  const label = key === "mic" ? "🎤 麦克风" : "🔊 音频";
  btn.textContent = `${label} ${on ? "开" : "关"}`;
  btn.dataset.on = on ? "1" : "0";
}
function wireToggle(btn, key) {
  btn.addEventListener("click", () => {
    const on = btn.dataset.on !== "1";
    setToggle(btn, key, on);
    if (ws && ws.readyState === 1) ws.send(JSON.stringify({ type: "control", key, on }));
  });
}
wireToggle(btnMic, "mic");
wireToggle(btnAudio, "audio");

// #1 运行时配置(活跃度/主动说话/世界模式/语音指令)→ config → body 转发大脑,热更新
function sendConfig(obj) {
  if (ws && ws.readyState === 1) ws.send(JSON.stringify(Object.assign({ type: "config" }, obj)));
}
const actSlider = document.getElementById("cfg-activity");
const actVal = document.getElementById("cfg-activity-val");
actSlider.addEventListener("input", () => {
  actVal.textContent = actSlider.value;
  sendConfig({ activity: parseFloat(actSlider.value) });
});
document.getElementById("cfg-speech").addEventListener("change", e => sendConfig({ allow_speech: e.target.checked }));
document.getElementById("cfg-world").addEventListener("change", e => sendConfig({ world_sense: e.target.checked }));
document.getElementById("cfg-voice-cmd").addEventListener("change", e => sendConfig({ voice_commands: e.target.checked }));
const lenSlider = document.getElementById("cfg-len"), lenVal = document.getElementById("cfg-len-val");
lenSlider.addEventListener("input", () => { lenVal.textContent = lenSlider.value; sendConfig({ max_len: parseInt(lenSlider.value) }); });
const tempSlider = document.getElementById("cfg-temp"), tempVal = document.getElementById("cfg-temp-val");
tempSlider.addEventListener("input", () => { tempVal.textContent = tempSlider.value; sendConfig({ temperature: parseFloat(tempSlider.value) }); });

// ---- 有机微动作:随机眨眼(偶发双眨)+ 扫视 + 耳朵抽动 —— 比纯 CSS 循环自然,是"高质量"的关键 ----
function blinkOnce(then) {
  lamb.classList.add("blinking");
  setTimeout(() => { lamb.classList.remove("blinking"); if (then) setTimeout(then, 110); }, 120);
}
(function scheduleBlink() {
  setTimeout(() => {
    blinkOnce(Math.random() < 0.25 ? blinkOnce : null);        // 25% 双眨
    scheduleBlink();
  }, 2200 + Math.random() * 4200);
})();
(function scheduleSaccade() {
  setTimeout(() => {
    // 说话/思考时眼位由状态 CSS 控制,不覆盖;仅平静/倾听时做微扫视
    if (!lamb.classList.contains("state-thinking") && !lamb.classList.contains("state-speaking")) {
      const x = (Math.random() - 0.5) * 10, y = (Math.random() - 0.5) * 6;
      eyesEl.style.transform = `translate(${x}px, ${y}px)`;
      setTimeout(() => { eyesEl.style.transform = ""; }, 700 + Math.random() * 700);   // 回正
    }
    scheduleSaccade();
  }, 1800 + Math.random() * 3600);
})();
(function scheduleEarTwitch() {
  setTimeout(() => {
    lamb.classList.add("ear-twitch");
    setTimeout(() => lamb.classList.remove("ear-twitch"), 260);
    scheduleEarTwitch();
  }, 6000 + Math.random() * 9000);
})();

let ws;
function connect() {
  ws = new WebSocket(`ws://${location.hostname || "127.0.0.1"}:${WS_PORT}`);
  ws.onmessage = e => { try { handle(JSON.parse(e.data)); } catch (_) {} };
  ws.onclose = () => { stateLabel.textContent = "身体未连接…"; setTimeout(connect, 1500); };
  ws.onopen = () => { stateLabel.textContent = "idle"; };
}
connect();

form.addEventListener("submit", e => {
  e.preventDefault();
  const t = textInput.value.trim();
  if (!t || !ws || ws.readyState !== 1) return;
  bubble(t, "you");
  ws.send(JSON.stringify({ type: "user_text", text: t }));
  textInput.value = "";
  setState("thinking"); showThinking();              // 发送即进思考态(#9,不等大脑回状态)
});
