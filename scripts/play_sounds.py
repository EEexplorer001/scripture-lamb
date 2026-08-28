#!/usr/bin/env python3
# 声音身份 demo:放小羊的合成小声音(body/sound)+ 升调说话(tts),听是不是"同一个小生物"。
#   ./.venv/bin/python scripts/play_sounds.py           # 全放
#   ./.venv/bin/python scripts/play_sounds.py warm       # 只放某个情绪音
import os, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripturelamb.body import sound
from scripturelamb.brain import tts


def play(data):
    if not data:
        return
    p = tempfile.mktemp(suffix=".wav")
    with open(p, "wb") as f:
        f.write(data)
    subprocess.run(["afplay", p])
    os.remove(p)


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if not only:
        # 升调说话 + 小声音交织:听整体是不是同一个可爱小生物
        print(f"▶ 升调说话(VOICE_PITCH={os.environ.get('VOICE_PITCH', tts.VOICE_PITCH)}):愿主的平安与你同在")
        play(tts.synthesize("愿主的平安与你同在"))
        time.sleep(0.5)
    for name in sound.names():
        if only and only not in name:
            continue
        print(f"▶ {name}")
        play(sound.synth(name))
        time.sleep(0.45)


if __name__ == "__main__":
    main()
