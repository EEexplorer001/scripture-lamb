from scripturelamb.body import audio


def test_record_cmd_is_vad_capture():
    # 采集命令必须带 silence 效果做 VAD(自动起录/断句),不是固定时长 trim
    cmd = audio.record_cmd("/tmp/x.wav", rate=16000)
    assert cmd[0] == audio.REC_BIN
    assert "silence" in cmd                    # VAD,不是死板 trim
    assert "trim" not in cmd
    assert "16000" in cmd and "/tmp/x.wav" in cmd


def test_record_cmd_respects_rate():
    assert "8000" in audio.record_cmd("/tmp/x.wav", rate=8000)


def test_play_cmd():
    cmd = audio.play_cmd("/tmp/y.wav")
    assert cmd == [audio.PLAY_BIN, "/tmp/y.wav"]
