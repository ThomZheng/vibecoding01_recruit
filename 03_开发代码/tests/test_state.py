import pytest

from core.models import ArenaState
from core.state import can_transition, init_session_state, reset_session, transition_state


def test_init_session_state():
    mock_state = {}
    init_session_state(mock_state)
    assert mock_state["arena_state"] == ArenaState.IDLE
    assert mock_state["messages"] == []
    assert mock_state["current_round"] == 0
    assert mock_state["is_running"] is False
    assert mock_state["error_message"] is None


def test_init_session_state_preserves_existing():
    mock_state = {"arena_state": ArenaState.FIGHTING, "current_round": 3}
    init_session_state(mock_state)
    assert mock_state["arena_state"] == ArenaState.FIGHTING
    assert mock_state["current_round"] == 3


def test_can_transition_idle_to_configured():
    allowed, reason = can_transition(ArenaState.IDLE, ArenaState.CONFIGURED, {})
    assert allowed is True


def test_can_transition_configured_to_fighting():
    allowed, reason = can_transition(ArenaState.CONFIGURED, ArenaState.FIGHTING, {})
    assert allowed is True


def test_can_transition_fighting_to_judging_insufficient_rounds():
    allowed, reason = can_transition(ArenaState.FIGHTING, ArenaState.JUDGING, {"current_round": 3})
    assert allowed is False
    assert "对话未完成" in reason


def test_can_transition_fighting_to_judging_sufficient_rounds():
    allowed, reason = can_transition(ArenaState.FIGHTING, ArenaState.JUDGING, {"current_round": 5})
    assert allowed is True


def test_can_transition_fighting_to_configured():
    allowed, reason = can_transition(ArenaState.FIGHTING, ArenaState.CONFIGURED, {})
    assert allowed is False
    assert "不允许修改参数" in reason


def test_can_transition_finished_to_idle():
    allowed, reason = can_transition(ArenaState.FINISHED, ArenaState.IDLE, {})
    assert allowed is True


def test_can_transition_invalid():
    allowed, reason = can_transition(ArenaState.IDLE, ArenaState.FIGHTING, {})
    assert allowed is False
    assert "非法状态转换" in reason


def test_transition_state_success():
    mock_state = {"arena_state": ArenaState.IDLE, "current_round": 0}
    success, reason = transition_state(mock_state, ArenaState.CONFIGURED)
    assert success is True
    assert mock_state["arena_state"] == ArenaState.CONFIGURED


def test_transition_state_failure():
    mock_state = {"arena_state": ArenaState.IDLE, "current_round": 0}
    success, reason = transition_state(mock_state, ArenaState.FIGHTING)
    assert success is False
    assert "非法状态转换" in reason
    assert mock_state["arena_state"] == ArenaState.IDLE


def test_reset_session():
    mock_state = {
        "messages": [{"role": "boss", "content": "hi"}],
        "arena_state": ArenaState.FINISHED,
        "judge_result": {"match_score": 80},
        "current_round": 5,
        "is_running": True,
        "error_message": "error",
    }
    reset_session(mock_state)
    assert mock_state["messages"] == []
    assert mock_state["arena_state"] == ArenaState.IDLE
    assert mock_state["judge_result"] is None
    assert mock_state["current_round"] == 0
    assert mock_state["is_running"] is False
    assert mock_state["error_message"] is None
