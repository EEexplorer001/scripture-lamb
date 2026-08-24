import pytest


@pytest.fixture
def sample_verses():
    # 最小样本:字段与 data/bible.json 一致(ref/ref_en/text)
    return [
        {"ref": "约翰福音 3:16", "ref_en": "John 3:16",
         "text": "神爱世人,甚至将他的独生子赐给他们  |  For God so loved the world"},
        {"ref": "约翰福音 3:17", "ref_en": "John 3:17",
         "text": "因为神差他的儿子降世,不是要定世人的罪  |  For God did not send his Son to condemn"},
        {"ref": "诗篇 23:1", "ref_en": "Psalms 23:1",
         "text": "耶和华是我的牧者,我必不至缺乏  |  Yahweh is my shepherd"},
    ]
