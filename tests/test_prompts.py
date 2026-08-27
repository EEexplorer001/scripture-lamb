from scripturelamb import prompts


def test_personas_share_base():
    assert "小羊" in prompts.FAITH_SYSTEM
    assert "小羊" in prompts.LIFE_SYSTEM
    assert "小羊" in prompts.PROFESSIONAL_SYSTEM


def test_all_personas_have_anti_confabulation_guard():
    for sys in (prompts.FAITH_SYSTEM, prompts.LIFE_SYSTEM, prompts.PROFESSIONAL_SYSTEM):
        assert "编造" in sys and "真正说过" in sys        # 别替对方编造事实


def test_faith_system_is_strict():
    assert "不" in prompts.FAITH_SYSTEM and "出处" in prompts.FAITH_SYSTEM


def test_life_system_is_soft():
    # 生活模式:点到为止、不强引
    assert "点到为止" in prompts.LIFE_SYSTEM


def test_professional_system_has_disclaimer():
    assert "专业" in prompts.PROFESSIONAL_SYSTEM


def test_build_faith_prompt_contains_context_and_query():
    hits = [("约翰福音 3:16", "神爱世人", 1.0)]
    p = prompts.build_faith_prompt("讲讲约3:16", hits)
    assert "约翰福音 3:16" in p and "神爱世人" in p
    assert "讲讲约3:16" in p
    assert "不要凭记忆" in p          # 防编造约束


def test_build_life_prompt_marks_verses_optional():
    hits = [("诗篇 23:1", "耶和华是我的牧者", 0.7)]
    p = prompts.build_life_prompt("今天好累", hits)
    assert "今天好累" in p
    assert "诗篇 23:1" in p
    assert "仅在" in p or "可选" in p   # 经文标注为可选


def test_build_professional_prompt_has_query():
    assert "报税" in prompts.build_professional_prompt("报税问题")


def test_crisis_response_has_hotline_and_care():
    r = prompts.build_crisis_response()
    assert "988" in r                  # 美国求助热线
    assert "热线" in r


def test_base_forbids_fabricating_external_world():
    # 天气/环境只据真实数据,不编造(修"阴天却说阳光好")
    assert "天气" in prompts.FAITH_SYSTEM and "编造" in prompts.LIFE_SYSTEM
