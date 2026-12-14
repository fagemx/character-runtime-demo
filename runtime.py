"""Turn-based clue access and evidence checks, extracted for offline review."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Any

EVIDENCE_MIN_CHARS = 4


@dataclass(frozen=True)
class Beat:
    id: str
    title: str
    goal: str
    done_when: str
    reveal: str
    title_hidden: bool = True
    require_player_evidence: bool = False


@dataclass(frozen=True)
class Plot:
    beats: tuple[Beat, ...]


@dataclass(frozen=True)
class RoleplayScenarioSpec:
    plot: Plot


def _invisible_to_markers(ch: str) -> bool:
    category = unicodedata.category(ch)
    return ch.isspace() or category[0] in "ZP" or category == "Cf"


def normalize_for_markers(text: str) -> str:
    """計算證據長度前，統一字形並排除空白、標點和不可見格式字元。"""
    folded = unicodedata.normalize("NFKC", text).casefold()
    return "".join(ch for ch in folded if not _invisible_to_markers(ch))


def current_beat(scenario: RoleplayScenarioSpec, state: dict[str, Any]) -> Beat | None:
    """取得目前的劇情節點，全部完成時回傳 None。"""
    index = int(state["plot"]["index"])
    beats = scenario.plot.beats
    return beats[index] if 0 <= index < len(beats) else None


def adjudicate_beat_done(
    scenario: RoleplayScenarioSpec,
    parent: dict[str, Any],
    plot: dict[str, Any],
    proposal: dict[str, Any] | None,
    *,
    user_message: str,
    reply: str,
) -> tuple[dict[str, Any], str | None]:
    """核對本輪引文及上一輪的進度，回傳進度與拒絕原因。"""
    raw = (proposal or {}).get("beat_done")
    if raw is None:
        return plot, None
    if not isinstance(raw, dict):
        return plot, "not_an_object"
    if raw.get("done") is not True:
        return plot, None
    beat = current_beat(scenario, parent)
    if beat is None:
        return plot, "no_current_beat"
    started = bool(parent["plot"]["started"])
    if not started and plot.get("started"):
        return plot, "started_this_turn"
    if started and int(parent["turn"]) == 0:
        return plot, "first_reply"
    evidence = raw.get("evidence")
    if not isinstance(evidence, str):
        return plot, "not_a_string"
    quote = evidence.strip()
    if len(normalize_for_markers(quote)) < EVIDENCE_MIN_CHARS:
        return plot, "evidence_too_short"
    if quote not in user_message and quote not in reply:
        return plot, "evidence_not_in_turn"
    if beat.require_player_evidence and quote not in user_message:
        return plot, "evidence_not_from_player"
    if not started:
        return {**plot, "cue": beat.id}, None
    return {
        **plot,
        "done": [*plot["done"], beat.id],
        "index": int(plot["index"]) + 1,
        "started": False,
    }, None


@dataclass(frozen=True)
class RevealView:
    """伺服器內部資料。演員、記錄員和玩家各自只取需要的欄位。"""

    revealed: tuple[str, ...] = ()
    current_goal: str | None = None
    current_reveal: str | None = None
    recorder_beat: dict[str, str] | None = None
    held: bool = False


def reveal_view(scenario: RoleplayScenarioSpec, state: dict[str, Any]) -> RevealView:
    """以本輪開始時的進度，決定哪些線索和完成條件可供使用。"""
    plot = state["plot"]
    done = set(plot["done"])
    revealed = tuple(
        beat.reveal for beat in scenario.plot.beats if beat.id in done and beat.reveal
    )
    beat = current_beat(scenario, state)
    if beat is None:
        return RevealView(revealed=revealed)
    started = bool(plot["started"])
    opened = started and int(state["turn"]) > 0
    recorder_beat = {"title": beat.title, "goal": beat.goal}
    if opened:
        recorder_beat["done_when"] = beat.done_when
        if beat.require_player_evidence:
            recorder_beat["done_when"] += "證據必須逐字引用本輪 user_message 裡客人自己的話。"
    return RevealView(
        revealed=revealed,
        current_goal=beat.goal,
        current_reveal=(beat.reveal or None) if opened else None,
        recorder_beat=recorder_beat,
        held=started and not opened and bool(beat.reveal),
    )


def progress_view(scenario: RoleplayScenarioSpec, state: dict[str, Any]) -> dict[str, Any]:
    """玩家只能看到已完成的線索，未開啟的節點可隱藏標題。"""
    plot = state["plot"]
    done = set(plot["done"])
    beats: list[dict[str, Any]] = []
    for index, beat in enumerate(scenario.plot.beats):
        if beat.id in done:
            status = "done"
        elif index == plot["index"] and plot["started"]:
            status = "current"
        else:
            status = "pending"
        shown = status != "pending" or not beat.title_hidden
        beats.append({"id": beat.id, "title": beat.title if shown else None, "status": status})
    return {
        "beats": beats,
        "revealed": list(reveal_view(scenario, state).revealed),
        "all_done": plot["index"] >= len(scenario.plot.beats),
    }
