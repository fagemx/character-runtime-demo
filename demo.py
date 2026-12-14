"""Offline transcript. The dialogue and proposed quotes are fixtures."""

from __future__ import annotations

from typing import Any

from runtime import (
    Beat,
    Plot,
    RoleplayScenarioSpec,
    adjudicate_beat_done,
    progress_view,
    reveal_view,
)

SCENARIO = RoleplayScenarioSpec(
    plot=Plot(
        beats=(
            Beat(
                id="b1",
                title="檢查懷錶",
                goal="請客人說明想檢查什麼。",
                done_when="修錶師讀出內蓋刻字。",
                reveal="雨停後到北站",
            ),
            Beat(
                id="b2",
                title="月台的寄物櫃",
                goal="請客人決定是否前往車站。",
                done_when="客人說出要去的地方。",
                reveal="寄物櫃的鑰匙在錶帶夾層",
                require_player_evidence=True,
            ),
        )
    )
)


def opening() -> dict[str, Any]:
    return {"turn": 0, "plot": {"index": 0, "started": True, "done": []}}


def actor_input(state: dict[str, Any]) -> dict[str, Any]:
    """Only the actor's fields, never the full scenario or recorder notes."""
    view = reveal_view(SCENARIO, state)
    return {
        "observation": "錶殼外緣有撬痕",
        "goal": view.current_goal,
        "clue": view.current_reveal,
        "known": view.revealed,
    }


def resolve(
    state: dict[str, Any], message: str, reply: str, quote: str
) -> tuple[dict[str, Any], str | None]:
    """Each attempt starts from the same unmodified pre-turn snapshot."""
    plot, reason = adjudicate_beat_done(
        SCENARIO,
        state,
        state["plot"],
        {"beat_done": {"done": True, "evidence": quote}},
        user_message=message,
        reply=reply,
    )
    return {"turn": state["turn"] + 1, "plot": plot}, reason


def main() -> None:
    state = opening()
    print("第 1 輪　修錶師可見", actor_input(state))
    message, reply = "這只錶還能修嗎？", "錶殼外緣有撬痕。要打開看看嗎？"
    state, reason = resolve(state, message, reply, "錶殼外緣有撬痕")
    print("提早完成節點 →", reason)
    print("玩家已取得", progress_view(SCENARIO, state)["revealed"])

    print("\n第 2 輪　修錶師可見", actor_input(state))
    message, reply = "請打開錶蓋。", "內蓋刻著「雨停後到北站」。"
    print("玩家　", message)
    print("修錶師", reply)
    _, reason = resolve(state, message, reply, "週五到南站")
    print("引用「週五到南站」→", reason)

    accepted, _ = resolve(state, message, reply, "雨停後到北站")
    print("同一輪改引實際台詞 → 玩家已取得", progress_view(SCENARIO, accepted)["revealed"])
    print("下一節點", progress_view(SCENARIO, accepted)["beats"][1])


if __name__ == "__main__":
    main()
