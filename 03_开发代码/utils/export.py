import json
from datetime import datetime

from core.models import DuelResult


def export_to_markdown(result: DuelResult) -> str:
    config = result.config
    judge = result.judge_result

    lines = [
        "# Project Arena — 面试对决报告",
        "",
        f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**耗时**: {result.duration_seconds:.1f}s",
        "",
        "## 对决配置",
        "",
        f"- **Boss 人设**: {config.boss_persona.value}",
        f"- **压力强度**: {config.pressure_level}/10",
        f"- **伪装度**: {config.mask_level.value}",
        f"- **总轮次**: {len(result.messages) // 2}",
        "",
    ]

    if config.resume_text:
        lines.extend([
            "## 候选人简历",
            "",
            f"{config.resume_text}",
            "",
        ])

    lines.extend([
        "## 对话记录",
        "",
    ])

    for i, msg in enumerate(result.messages, 1):
        role = "🔥 Boss" if msg.role == "boss" else "🎭 Candidate"
        lines.append(f"### 第 {i} 轮 — {role}")
        lines.append("")
        lines.append(msg.content)
        lines.append("")

    if judge:
        lines.extend([
            "## 裁判评分",
            "",
            f"- **匹配度**: {judge.match_score}/100",
            f"- **一致性**: {judge.consistency_score}/100",
            f"- **诚实度**: {judge.honesty_score}/100",
            "",
        ])

        if judge.red_flags:
            lines.append("### 🚩 红旗标记")
            lines.append("")
            for flag in judge.red_flags:
                lines.append(f"- {flag}")
            lines.append("")

        if judge.analysis:
            lines.extend([
                "### 📝 综合分析",
                "",
                judge.analysis,
                "",
            ])

    return "\n".join(lines)


def export_to_json(result: DuelResult) -> str:
    data = {
        "generated_at": datetime.now().isoformat(),
        "duration_seconds": result.duration_seconds,
        "config": {
            "boss_persona": result.config.boss_persona.value,
            "pressure_level": result.config.pressure_level,
            "mask_level": result.config.mask_level.value,
            "max_rounds": result.config.max_rounds,
            "resume_text": result.config.resume_text,
        },
        "messages": [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp,
                "metadata": msg.metadata,
            }
            for msg in result.messages
        ],
        "judge_result": {
            "match_score": result.judge_result.match_score,
            "consistency_score": result.judge_result.consistency_score,
            "honesty_score": result.judge_result.honesty_score,
            "red_flags": result.judge_result.red_flags,
            "analysis": result.judge_result.analysis,
        } if result.judge_result else None,
    }
    return json.dumps(data, ensure_ascii=False, indent=2)
