import streamlit as st
from dotenv import load_dotenv

from core.models import ArenaState, BossPersona, DuelConfig, MaskLevel
from core.orchestrator import DuelOrchestrator
from core.state import add_message, init_session_state, reset_session, transition_state
from llm.openai_client import OpenAIClient
from utils.export import export_to_json, export_to_markdown

load_dotenv()

st.set_page_config(
    page_title="Project Arena - AI互搏沙盒",
    page_icon="🥊",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_session_state(st.session_state)

st.title("🥊 Project Arena")
st.subheader("AI 数字孪生互搏沙盒")

st.sidebar.title("⚙️ 控制台")

st.sidebar.markdown("### 1. 选择 Boss 人设")
boss_persona = st.sidebar.selectbox(
    "Boss 人设",
    options=[p.value for p in BossPersona],
    format_func=lambda x: {
        "tech_geek": "🔧 技术极客 (Tech Geek)",
        "business_pragmatic": "💼 业务务实 (Business Pragmatic)",
        "pressure_tester": "🔥 压力测试 (Pressure Tester)",
    }.get(x, x),
    key="boss_persona"
)

st.sidebar.markdown("### 2. 设置压力强度")
pressure_level = st.sidebar.slider("压力强度", 1, 10, 5, key="pressure_level")

st.sidebar.markdown("### 3. 选择候选人伪装度")
mask_level = st.sidebar.selectbox(
    "伪装度",
    options=[m.value for m in MaskLevel],
    format_func=lambda x: {
        "honest": "🟢 实干且坦诚 (Honest)",
        "moderate": "🟡 适度包装 (Moderate)",
        "expert": "🔴 资深包装 (Expert)",
    }.get(x, x),
    key="mask_level"
)

st.sidebar.markdown("### 4. 粘贴简历")
resume_text = st.sidebar.text_area(
    "简历内容",
    placeholder="在此粘贴候选人的简历文本...",
    height=150,
    key="resume_text"
)

st.sidebar.markdown("---")

if st.sidebar.button("🚀 开始对决", type="primary", use_container_width=True):
    st.session_state["duel_config"] = DuelConfig(
        boss_persona=BossPersona(boss_persona),
        pressure_level=pressure_level,
        mask_level=MaskLevel(mask_level),
        resume_text=resume_text,
        max_rounds=5,
    )
    reset_session(st.session_state)
    transition_state(st.session_state, ArenaState.CONFIGURED)
    st.rerun()

if st.sidebar.button("🔄 重置", use_container_width=True):
    reset_session(st.session_state)
    st.rerun()

st.sidebar.markdown("---")

state = st.session_state.get('arena_state', ArenaState.IDLE)
round_num = st.session_state.get('current_round', 0)

st.sidebar.markdown(f"**当前状态**: `{state.value}`")
st.sidebar.markdown(f"**当前轮次**: `{round_num} / 5`")

progress = round_num / 5
st.sidebar.progress(progress, text=f"进度 {int(progress * 100)}%")

if state == ArenaState.IDLE:
    st.info("👈 请在左侧控制面板配置参数，然后点击「开始对决」")

elif state == ArenaState.CONFIGURED:
    config = st.session_state.get("duel_config", DuelConfig())

    st.markdown("### 📋 对决配置确认")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Boss 人设", config.boss_persona.value)
    with col2:
        st.metric("压力强度", f"{config.pressure_level}/10")
    with col3:
        st.metric("伪装度", config.mask_level.value)

    if resume_text:
        with st.expander("📄 简历预览"):
            st.text(resume_text[:500] + ("..." if len(resume_text) > 500 else ""))

    if st.button("▶️ 启动 AI 对决", type="primary"):
        transition_state(st.session_state, ArenaState.FIGHTING)
        st.session_state["is_running"] = True
        st.session_state["orchestrator"] = DuelOrchestrator(config)
        st.rerun()

elif state == ArenaState.FIGHTING:
    st.warning("⚔️ 对决进行中...")

    messages = st.session_state.get("messages", [])
    if messages:
        st.markdown("### 💬 实时对话")
        for msg in messages:
            if msg.role == "boss":
                with st.chat_message("user", avatar="🔥"):
                    st.markdown(f"**Boss**: {msg.content}")
            else:
                with st.chat_message("assistant", avatar="🎭"):
                    st.markdown(f"**Candidate**: {msg.content}")

    current_round = st.session_state.get("current_round", 0)
    if st.session_state.get("is_running") and current_round < 5:
        st.info(f"第 {current_round + 1} 轮对话生成中...")

        with st.spinner("AI 正在思考..."):
            orchestrator = st.session_state.get("orchestrator")
            if orchestrator:
                boss_msg, candidate_msg = orchestrator.run_round()
                add_message(st.session_state, "boss", boss_msg.content, boss_msg.metadata)
                add_message(st.session_state, "candidate", candidate_msg.content, candidate_msg.metadata)
                st.session_state["current_round"] += 1

        st.rerun()
    else:
        st.session_state["is_running"] = False
        transition_state(st.session_state, ArenaState.JUDGING)
        st.rerun()

elif state == ArenaState.JUDGING:
    st.info("📝 正在生成裁判报告...")

    messages = st.session_state.get("messages", [])
    if messages:
        st.markdown("### 💬 完整对话记录")
        for msg in messages:
            if msg.role == "boss":
                with st.chat_message("user", avatar="🔥"):
                    st.markdown(f"**Boss**: {msg.content}")
            else:
                with st.chat_message("assistant", avatar="🎭"):
                    st.markdown(f"**Candidate**: {msg.content}")

    if st.button("📊 查看评分结果", type="primary"):
        with st.spinner("裁判正在评分..."):
            orchestrator = st.session_state.get("orchestrator")
            if orchestrator:
                duel_result = orchestrator.run_judge()
                st.session_state["judge_result"] = duel_result.judge_result
                st.session_state["duel_result"] = duel_result
            else:
                from core.models import JudgeResult
                st.session_state["judge_result"] = JudgeResult(
                    match_score=0,
                    consistency_score=0,
                    honesty_score=0,
                    red_flags=["裁判代理未初始化"],
                    analysis="无法生成评分，请重新启动对决。",
                )

        transition_state(st.session_state, ArenaState.FINISHED)
        st.rerun()

elif state == ArenaState.FINISHED:
    result = st.session_state.get("judge_result")
    duel_result = st.session_state.get("duel_result")

    if result:
        st.success("🏁 对决结束")

        st.markdown("### 📊 评分结果")
        col1, col2, col3 = st.columns(3)
        with col1:
            delta = result.match_score - 60
            st.metric("匹配度", f"{result.match_score}/100", delta=f"{delta:+d}" if delta else None)
        with col2:
            delta = result.consistency_score - 60
            st.metric("一致性", f"{result.consistency_score}/100", delta=f"{delta:+d}" if delta else None)
        with col3:
            delta = result.honesty_score - 60
            st.metric("诚实度", f"{result.honesty_score}/100", delta=f"{delta:+d}" if delta else None)

        if result.red_flags:
            st.markdown("### 🚩 红旗标记")
            for flag in result.red_flags:
                st.error(f"- {flag}")

        if result.analysis:
            st.markdown("### 📝 综合分析")
            st.info(result.analysis)

        if duel_result:
            st.markdown("---")
            col4, col5 = st.columns(2)
            with col4:
                st.metric("⏱️ 耗时", f"{duel_result.duration_seconds:.1f}s")
            with col5:
                st.metric("💬 总轮次", f"{len(duel_result.messages) // 2}")

            st.markdown("### 📥 导出报告")
            col_md, col_json = st.columns(2)
            with col_md:
                md_content = export_to_markdown(duel_result)
                st.download_button(
                    label="📄 下载 Markdown",
                    data=md_content,
                    file_name=f"arena_report_{int(duel_result.duration_seconds)}.md",
                    mime="text/markdown",
                )
            with col_json:
                json_content = export_to_json(duel_result)
                st.download_button(
                    label="📋 下载 JSON",
                    data=json_content,
                    file_name=f"arena_report_{int(duel_result.duration_seconds)}.json",
                    mime="application/json",
                )
    else:
        st.error("评分结果丢失")

    messages = st.session_state.get("messages", [])
    if messages:
        st.markdown("---")
        st.markdown("### 💬 完整对话记录")
        for msg in messages:
            if msg.role == "boss":
                with st.chat_message("user", avatar="🔥"):
                    st.markdown(f"**Boss**: {msg.content}")
            else:
                with st.chat_message("assistant", avatar="🎭"):
                    st.markdown(f"**Candidate**: {msg.content}")