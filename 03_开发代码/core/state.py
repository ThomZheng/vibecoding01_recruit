import time

from core.models import ArenaState, DuelConfig, JudgeResult, Message


SESSION_KEYS = {
    "duel_config": DuelConfig,
    "messages": list,
    "arena_state": ArenaState,
    "judge_result": JudgeResult,
    "current_round": int,
    "is_running": bool,
    "error_message": str,
}


def init_session_state(st_session_state):
    defaults = {
        "duel_config": DuelConfig(),
        "messages": [],
        "arena_state": ArenaState.IDLE,
        "judge_result": None,
        "current_round": 0,
        "is_running": False,
        "error_message": None,
    }
    for key, value in defaults.items():
        if key not in st_session_state:
            st_session_state[key] = value


def can_transition(current: ArenaState, target: ArenaState, context: dict) -> tuple[bool, str]:
    valid_transitions = {
        ArenaState.IDLE: [ArenaState.CONFIGURED],
        ArenaState.CONFIGURED: [ArenaState.FIGHTING, ArenaState.IDLE],
        ArenaState.FIGHTING: [ArenaState.JUDGING, ArenaState.ERROR],
        ArenaState.JUDGING: [ArenaState.FINISHED, ArenaState.ERROR],
        ArenaState.FINISHED: [ArenaState.IDLE],
        ArenaState.ERROR: [ArenaState.IDLE, ArenaState.FIGHTING],
    }

    if current == ArenaState.FIGHTING and target == ArenaState.CONFIGURED:
        return False, "对决进行中，不允许修改参数"

    if target not in valid_transitions.get(current, []):
        return False, f"非法状态转换: {current.value} -> {target.value}"

    if current == ArenaState.FIGHTING and target == ArenaState.JUDGING:
        if context.get("current_round", 0) < 5:
            return False, "对话未完成，无法进行裁判评分"

    return True, ""


def transition_state(st_session_state, target: ArenaState, context: dict = None) -> tuple[bool, str]:
    context = context or {}
    context.setdefault("current_round", st_session_state.get("current_round", 0))

    current = st_session_state.get("arena_state", ArenaState.IDLE)
    allowed, reason = can_transition(current, target, context)

    if allowed:
        st_session_state["arena_state"] = target
        return True, ""
    return False, reason


def add_message(st_session_state, role: str, content: str, metadata: dict = None):
    msg = Message(role=role, content=content, timestamp=time.time(), metadata=metadata)
    st_session_state["messages"].append(msg)


def reset_session(st_session_state):
    st_session_state["messages"] = []
    st_session_state["arena_state"] = ArenaState.IDLE
    st_session_state["judge_result"] = None
    st_session_state["current_round"] = 0
    st_session_state["is_running"] = False
    st_session_state["error_message"] = None
