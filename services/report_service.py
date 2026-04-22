import random
from typing import Dict, Any

from services.question_bank import JOB_LABELS, get_question_by_id
from services.interview_service import normalize_state


DEMO_PACKS = [
    {
        "score": 87,
        "score_label": "竞争力良好",
        "score_badge": "表现稳定",
        "summary": "职策AI 认为你在本轮面试中展现出较强的知识覆盖面和较稳的临场表达，整体达到岗位面试的正向通过区间。",
        "dimensions": [
            {"name": "技术基础", "score": 90, "comment": "基础概念掌握扎实，客观题正确率较高。"},
            {"name": "问题分析", "score": 86, "comment": "能够围绕问题展开，但部分回答可再聚焦。"},
            {"name": "逻辑表达", "score": 84, "comment": "表达流畅，结构较清晰，个别回答可更精炼。"},
            {"name": "岗位匹配", "score": 88, "comment": "体现出较好的岗位理解和学习潜力。"},
        ],
        "strengths": [
            "能够快速进入答题状态，整体完成度较高。",
            "客观题作答稳定，基础知识点识别较准确。",
            "简答题能给出方向性答案，具备继续深挖的空间。",
        ],
        "weaknesses": [
            "部分开放题回答停留在概念层，案例支撑还不够。",
            "个别答案缺少先结论后展开的表达习惯。",
            "面对追问时可进一步增强条理性与场景化说明。",
        ],
        "suggestions": [
            "建议针对高频岗位题建立自己的“三段式回答模板”。",
            "复盘本轮错题，补强易混概念与基础细节。",
            "继续做简答题专项训练，提升表达密度和案例落地感。",
        ],
        "stages": [
            {"title": "第一阶段：快速识别", "text": "职策AI 已基于你的题型作答情况完成知识标签识别，并锁定本轮核心考察范围。"},
            {"title": "第二阶段：多维评估", "text": "系统从技术基础、表达结构、岗位贴合度三个方向完成静态分析。"},
            {"title": "第三阶段：训练建议", "text": "结合本轮作答节奏，建议继续强化开放题表达和错题复盘。"},
        ],
    },
    {
        "score": 82,
        "score_label": "可继续提升",
        "score_badge": "潜力可塑",
        "summary": "职策AI 认为你具备岗位基础能力，但本轮表现仍存在一定波动，尤其在主观题展开和答题稳定性上还有提升空间。",
        "dimensions": [
            {"name": "技术基础", "score": 84, "comment": "具备基础认知，但个别细节点仍需巩固。"},
            {"name": "问题分析", "score": 81, "comment": "能抓住部分重点，但深度和完整性略有不足。"},
            {"name": "逻辑表达", "score": 80, "comment": "表达基本顺畅，但回答结构仍可优化。"},
            {"name": "岗位匹配", "score": 83, "comment": "岗位方向整体匹配，仍需通过练习增强稳定性。"},
        ],
        "strengths": [
            "完成了完整的混合题型作答流程，表现出较好参与度。",
            "对核心概念具备基本理解，方向判断总体正确。",
            "在主观题中能够给出初步思路，具备继续训练价值。",
        ],
        "weaknesses": [
            "简答题信息密度偏低，关键点覆盖不够完整。",
            "客观题与主观题之间表现存在一定波动。",
            "答题结构偶有松散，缺少统一表达模板支撑。",
        ],
        "suggestions": [
            "建议先围绕岗位高频考点做系统梳理，再进入套题训练。",
            "简答题优先训练“定义 + 原因 + 示例”的基本表达框架。",
            "通过阶段性复盘提升正确率稳定性和回答完整度。",
        ],
        "stages": [
            {"title": "第一阶段：行为观察", "text": "职策AI 已记录本轮作答节奏与题型分布，初步建立表现画像。"},
            {"title": "第二阶段：能力拟合", "text": "系统对你的基础能力和岗位适配程度进行了静态映射分析。"},
            {"title": "第三阶段：提升路径", "text": "基于当前得分区间，建议优先强化基础题稳定性与主观题展开能力。"},
        ],
    },
]


def _build_question_overview(state: Dict[str, Any]) -> Dict[str, int]:
    normalized = normalize_state(state)
    total = len(normalized.get("selected_question_ids", []))
    statuses = normalized.get("answer_statuses", [])
    answered = sum(1 for s in statuses if s and s != "unanswered")
    objective_correct = sum(1 for s in statuses if s == "correct")
    objective_wrong = sum(1 for s in statuses if s == "wrong")

    short_done = 0
    job = normalized.get("current_job")
    for index, question_id in enumerate(normalized.get("selected_question_ids", [])):
        question = get_question_by_id(job, question_id) or {}
        if question.get("type") == "short_answer" and index < len(statuses) and statuses[index] == "answered":
            short_done += 1

    return {
        "total": total,
        "answered": answered,
        "objective_correct": objective_correct,
        "objective_wrong": objective_wrong,
        "short_done": short_done,
    }


def build_report(state: Dict[str, Any]) -> Dict[str, Any]:
    normalized = normalize_state(state)
    pack = random.choice(DEMO_PACKS)
    overview = _build_question_overview(normalized)

    return {
        "ai_name": "职策AI",
        "job": JOB_LABELS.get(normalized.get("current_job"), "未知岗位"),
        "difficulty": "自定义题量",
        "mode": "题型自由配置",
        "total_questions": len(normalized.get("selected_question_ids", [])),
        "score": pack["score"],
        "score_label": pack["score_label"],
        "score_badge": pack["score_badge"],
        "summary": pack["summary"],
        "dimensions": pack["dimensions"],
        "strengths": pack["strengths"],
        "weaknesses": pack["weaknesses"],
        "suggestions": pack["suggestions"],
        "stages": pack["stages"],
        "chat_log": normalized.get("chat_log", []),
        "question_overview": overview,
    }
