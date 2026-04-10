import pytest
from lib.flag_parser import parse_flags, FlagParseError


def test_parses_all_required_flags():
    text = '/approve-request --type bug --title "Fix login" --priority high --webhook https://example.com/result'
    result = parse_flags(text)
    assert result["type"] == "bug"
    assert result["title"] == "Fix login"
    assert result["priority"] == "high"
    assert result["webhook"] == "https://example.com/result"


def test_parses_optional_flags():
    text = '--type task --title "Deploy" --priority normal --webhook https://x.com --desc "Deploy v2" --link https://gitlab.com/mr/1'
    result = parse_flags(text)
    assert result["desc"] == "Deploy v2"
    assert result["link"] == "https://gitlab.com/mr/1"


def test_missing_required_flag_raises():
    text = '--type bug --title "Fix" --priority high'  # missing --webhook
    with pytest.raises(FlagParseError) as exc:
        parse_flags(text)
    assert "webhook" in str(exc.value)


def test_invalid_type_raises():
    text = '--type unknown --title "x" --priority high --webhook https://x.com'
    with pytest.raises(FlagParseError) as exc:
        parse_flags(text)
    assert "type" in str(exc.value)


def test_invalid_priority_raises():
    text = '--type bug --title "x" --priority urgent --webhook https://x.com'
    with pytest.raises(FlagParseError) as exc:
        parse_flags(text)
    assert "priority" in str(exc.value)


def test_title_without_quotes():
    text = '--type task --title Deploy --priority low --webhook https://x.com'
    result = parse_flags(text)
    assert result["title"] == "Deploy"


def test_missing_optional_flags_return_empty_string():
    text = '--type bug --title "Fix" --priority high --webhook https://x.com'
    result = parse_flags(text)
    assert result["desc"] == ""
    assert result["link"] == ""


def test_empty_title_raises():
    text = '--type bug --title "" --priority high --webhook https://x.com'
    with pytest.raises(FlagParseError) as exc:
        parse_flags(text)
    assert "title" in str(exc.value)


def test_invalid_webhook_scheme_raises():
    text = '--type bug --title "Fix" --priority high --webhook mysite.com'
    with pytest.raises(FlagParseError) as exc:
        parse_flags(text)
    assert "webhook" in str(exc.value)


def test_duplicate_flag_raises():
    text = '--type bug --type task --title "Fix" --priority high --webhook https://x.com'
    with pytest.raises(FlagParseError) as exc:
        parse_flags(text)
    assert "Duplicate" in str(exc.value)
