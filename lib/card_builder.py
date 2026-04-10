from datetime import datetime
from typing import Dict


PRIORITY_EMOJI = {"high": "🔴", "normal": "🟡", "low": "🟢"}
TYPE_LABEL = {
    "bug": "BUG",
    "code_review": "CODE REVIEW",
    "deployment": "DEPLOYMENT",
    "task": "TASK",
    "other": "OTHER",
}


def _make_parameters(flags: Dict[str, str], requester: str, action: str) -> list:
    """Embed all request data into button parameters."""
    return [
        {"key": "action", "value": action},
        {"key": "type", "value": flags["type"]},
        {"key": "title", "value": flags["title"]},
        {"key": "priority", "value": flags["priority"]},
        {"key": "desc", "value": flags.get("desc", "")},
        {"key": "link", "value": flags.get("link", "")},
        {"key": "webhook", "value": flags["webhook"]},
        {"key": "requester", "value": requester},
        {"key": "actioned", "value": "false"},
    ]


def _base_widgets(flags: Dict[str, str], requester: str) -> list:
    """Shared info widgets shown on both pending and actioned cards."""
    priority = flags["priority"]
    widgets = [
        {"decoratedText": {"topLabel": "Requested by", "text": requester}},
        {
            "decoratedText": {
                "topLabel": "Priority",
                "text": f"{PRIORITY_EMOJI.get(priority, '')} {priority.upper()}",
            }
        },
    ]
    if flags.get("desc"):
        widgets.append(
            {"decoratedText": {"topLabel": "Description", "text": flags["desc"]}}
        )
    if flags.get("link"):
        widgets.append(
            {
                "decoratedText": {
                    "topLabel": "Link",
                    "text": "🔗 View Link",
                    "onClick": {"openLink": {"url": flags["link"]}},
                }
            }
        )
    return widgets


def build_pending_card(flags: Dict[str, str], requester: str) -> dict:
    """Build an interactive card with Approve and Reject buttons."""
    type_label = TYPE_LABEL.get(flags["type"], flags["type"].upper())

    widgets = _base_widgets(flags, requester)
    widgets.append(
        {
            "buttonList": {
                "buttons": [
                    {
                        "text": "✅ APPROVE",
                        "onClick": {
                            "action": {
                                "function": "handle_action",
                                "parameters": _make_parameters(
                                    flags, requester, "approve"
                                ),
                            }
                        },
                    },
                    {
                        "text": "❌ REJECT",
                        "onClick": {
                            "action": {
                                "function": "handle_action",
                                "parameters": _make_parameters(
                                    flags, requester, "reject"
                                ),
                            }
                        },
                    },
                ]
            }
        }
    )

    return {
        "cardsV2": [
            {
                "cardId": "approval-card",
                "card": {
                    "header": {
                        "title": f"🔔 Approval Request — {type_label}",
                        "subtitle": flags["title"],
                    },
                    "sections": [{"widgets": widgets}],
                },
            }
        ]
    }


def build_actioned_card(
    flags: Dict[str, str],
    requester: str,
    action: str,
    actioned_by: str,
    actioned_at: str,
) -> dict:
    """Build the updated card shown after Approve or Reject is clicked."""
    if action not in ("approve", "reject"):
        raise ValueError(f"Invalid action '{action}'. Must be 'approve' or 'reject'.")

    type_label = TYPE_LABEL.get(flags["type"], flags["type"].upper())

    try:
        dt = datetime.fromisoformat(actioned_at)
        formatted_time = dt.strftime("%b %d, %H:%M")
    except ValueError:
        formatted_time = actioned_at

    action_label = "Approved" if action == "approve" else "Rejected"
    action_emoji = "✅" if action == "approve" else "❌"

    widgets = _base_widgets(flags, requester)
    widgets.append(
        {
            "decoratedText": {
                "topLabel": "Decision",
                "text": f"{action_emoji} {action_label} by {actioned_by} — {formatted_time}",
            }
        }
    )

    return {
        "cardsV2": [
            {
                "cardId": "approval-card",
                "card": {
                    "header": {
                        "title": f"🔔 Approval Request — {type_label}",
                        "subtitle": flags["title"],
                    },
                    "sections": [{"widgets": widgets}],
                },
            }
        ]
    }
