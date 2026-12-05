"""Unit tests for 14-style ASS caption generation and word grouping."""

from app.config import CAPTION_STYLES
from app.services.caption_service import WordTiming, build_ass_subtitles, group_words_into_cues


def test_group_words_respects_max_words_and_gaps():
    words = [
        WordTiming("This", 0.0, 0.25),
        WordTiming("is", 0.26, 0.40),
        WordTiming("actually", 0.41, 0.80),
        WordTiming("huge!", 0.82, 1.15),
        WordTiming("Next", 2.00, 2.30),
        WordTiming("tip", 2.32, 2.60),
    ]
    cues = group_words_into_cues(words, max_words=3)
    assert len(cues) == 3
    assert [w.word for w in cues[0]] == ["This", "is", "actually"]
    assert [w.word for w in cues[1]] == ["huge!"]
    assert [w.word for w in cues[2]] == ["Next", "tip"]


def test_all_14_caption_styles_render_valid_ass():
    assert len(CAPTION_STYLES) == 14
    words = [
        WordTiming("Zero", 0.1, 0.4),
        WordTiming("cost", 0.45, 0.8),
        WordTiming("viral", 0.85, 1.2),
        WordTiming("clips", 1.25, 1.7),
    ]
    for style_id in CAPTION_STYLES:
        ass = build_ass_subtitles(words, style_id=style_id)
        assert "[Script Info]" in ass
        assert "[V4+ Styles]" in ass
        assert "[Events]" in ass
        assert "Dialogue: 0," in ass
