import pytest

from clipper.clips import parse_clip, parse_clips, parse_time, safe_filename


@pytest.mark.parametrize("raw,expected", [
    ("75", 75), ("1:15", 75), ("01:01:15", 3675), ("1m15s", 75), ("1h", 3600), ("2.5", 2.5), ("0:02,5", 2.5),
])
def test_parse_time(raw, expected):
    assert parse_time(raw) == expected


@pytest.mark.parametrize("raw", ["", "abc", "1:2:3:4", "1:x"])
def test_parse_time_invalid(raw):
    with pytest.raises(ValueError):
        parse_time(raw)


def test_parse_clip_with_name():
    c = parse_clip("1:10-1:45 Gol de media cancha")
    assert (c.start, c.end, c.name) == (70, 105, "Gol de media cancha")


def test_parse_clip_variants():
    assert parse_clip("1:10 a 1:45").end == 105
    assert parse_clip("10 – 20 | Intro").name == "Intro"
    assert parse_clip("1m-2m").name is None


def test_parse_clip_end_before_start():
    with pytest.raises(ValueError):
        parse_clip("2:00-1:00")


def test_parse_clips_skips_blank_and_comments():
    clips = parse_clips("# lista\n0:10-0:20 A\n\n0:30-0:40\n")
    assert len(clips) == 2


def test_safe_filename():
    assert safe_filename('a/b:c*?"d') == "a b c d"


def test_parse_clips_semicolons():
    clips = parse_clips("0:10-0:20 A; 1:00-1:30 B;")
    assert [(c.start, c.end, c.name) for c in clips] == [(10, 20, "A"), (60, 90, "B")]
