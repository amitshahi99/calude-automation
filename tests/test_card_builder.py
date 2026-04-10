import pytest
from lib.card_builder import build_pending_card, build_actioned_card


SAMPLE_FLAGS = {
    "type": "bug",
    "title": "Fix login issue",
    "priority": "high",
    "desc": "Login fails for MBL users",
    "link": "https://gitlab.amniltech.com/mr/1",
    "webhook": "https://your-system.com/result",
}


def test_pending_card_has_correct_header():
    card = build_pending_card(flags=SAMPLE_FLAGS, requester="Sagar Rai")
    header = card["cardsV2"][0]["card"]["header"]
    assert "BUG" in header["title"]
    assert "Fix login issue" in header["subtitle"]


def test_pending_card_shows_requester():
    card = build_pending_card(flags=SAMPLE_FLAGS, requester="Sagar Rai")
    card_text = str(card)
    assert "Sagar Rai" in card_text


def test_pending_card_shows_priority_high():
    card = build_pending_card(flags=SAMPLE_FLAGS, requester="Sagar Rai")
    card_text = str(card)
    assert "HIGH" in card_text


def test_pending_card_has_approve_and_reject_buttons():
    card = build_pending_card(flags=SAMPLE_FLAGS, requester="Sagar Rai")
    card_text = str(card)
    assert "APPROVE" in card_text
    assert "REJECT" in card_text


def test_pending_card_embeds_webhook_in_buttons():
    card = build_pending_card(flags=SAMPLE_FLAGS, requester="Sagar Rai")
    card_text = str(card)
    assert "https://your-system.com/result" in card_text


def test_pending_card_embeds_actioned_false():
    card = build_pending_card(flags=SAMPLE_FLAGS, requester="Sagar Rai")
    card_text = str(card)
    assert "actioned" in card_text
    assert "false" in card_text


def test_pending_card_hides_link_widget_when_no_link():
    flags_no_link = {**SAMPLE_FLAGS, "link": ""}
    card = build_pending_card(flags=flags_no_link, requester="Sagar Rai")
    card_text = str(card)
    assert "View Link" not in card_text


def test_actioned_card_shows_approved_status():
    card = build_actioned_card(
        flags=SAMPLE_FLAGS,
        requester="Sagar Rai",
        action="approve",
        actioned_by="Bikram Thapa",
        actioned_at="2026-04-10T09:15:00",
    )
    card_text = str(card)
    assert "Approved" in card_text
    assert "Bikram Thapa" in card_text


def test_actioned_card_shows_rejected_status():
    card = build_actioned_card(
        flags=SAMPLE_FLAGS,
        requester="Sagar Rai",
        action="reject",
        actioned_by="Ram Sharma",
        actioned_at="2026-04-10T10:00:00",
    )
    card_text = str(card)
    assert "Rejected" in card_text
    assert "Ram Sharma" in card_text


def test_actioned_card_has_no_buttons():
    card = build_actioned_card(
        flags=SAMPLE_FLAGS,
        requester="Sagar Rai",
        action="approve",
        actioned_by="Bikram Thapa",
        actioned_at="2026-04-10T09:15:00",
    )
    card_text = str(card)
    assert "APPROVE" not in card_text
    assert "REJECT" not in card_text


def test_actioned_card_invalid_action_raises():
    with pytest.raises(ValueError) as exc:
        build_actioned_card(
            flags=SAMPLE_FLAGS,
            requester="Sagar Rai",
            action="approved",  # wrong — should be "approve" not "approved"
            actioned_by="Bikram Thapa",
            actioned_at="2026-04-10T09:15:00",
        )
    assert "Invalid action" in str(exc.value)
