import json
from pathlib import Path
from typing import Dict, List, Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
QUESTION_BANK_DIR = BASE_DIR / 'data' / 'question_banks'

JOB_LABELS = {
    'python_backend': 'Python 后端开发',
    'test_development': '测试开发',
}

QUESTION_TYPE_LABELS = {
    'choice': '选择题',
    'judge': '判断题',
    'short_answer': '简答题',
}


def _default_question_bank(job_id: str) -> Dict[str, Any]:
    return {
        'job_id': job_id,
        'job_label': JOB_LABELS.get(job_id, job_id),
        'questions': [],
    }


def _normalize_question(raw: Dict[str, Any]) -> Dict[str, Any]:
    question_type = raw.get('question_type', 'short_answer')
    follow_up = raw.get('follow_up', [])
    if isinstance(follow_up, str):
        follow_up = [follow_up]

    return {
        'id': raw.get('id', ''),
        'type': question_type,
        'question': raw.get('stem', ''),
        'category': raw.get('question_category', ''),
        'difficulty': raw.get('difficulty', ''),
        'options': raw.get('options', []),
        'answer': raw.get('answer', ''),
        'analysis': raw.get('analysis', ''),
        'knowledge_points': raw.get('knowledge_points', []),
        'reference_points': raw.get('reference_points', []),
        'follow_up': follow_up,
        'score_dimensions': raw.get('score_dimensions', []),
    }


def load_job_meta(job_id: str) -> Dict[str, Any]:
    file_path = QUESTION_BANK_DIR / f'{job_id}.json'
    if not file_path.exists():
        return _default_question_bank(job_id)

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else _default_question_bank(job_id)
    except Exception:
        return _default_question_bank(job_id)


def load_job_question_bank(job_id: str) -> List[Dict[str, Any]]:
    data = load_job_meta(job_id)
    questions = data.get('questions', [])
    if not isinstance(questions, list):
        return []

    normalized_questions = []
    for item in questions:
        if isinstance(item, dict):
            normalized_questions.append(_normalize_question(item))
    return normalized_questions


def get_job_labels() -> Dict[str, str]:
    labels = JOB_LABELS.copy()
    for job_id in JOB_LABELS:
        meta = load_job_meta(job_id)
        job_label = meta.get('job_label')
        if isinstance(job_label, str) and job_label.strip():
            labels[job_id] = job_label.strip()
    return labels


def get_question_type_counts(job_id: str) -> Dict[str, int]:
    counts = {'choice': 0, 'judge': 0, 'short_answer': 0}
    for question in load_job_question_bank(job_id):
        q_type = question.get('type')
        if q_type in counts:
            counts[q_type] += 1
    return counts


def get_all_job_question_type_counts() -> Dict[str, Dict[str, int]]:
    return {job_id: get_question_type_counts(job_id) for job_id in JOB_LABELS}


def get_job_question_map(job_id: str) -> Dict[str, Dict[str, Any]]:
    question_map: Dict[str, Dict[str, Any]] = {}
    for question in load_job_question_bank(job_id):
        qid = str(question.get('id', '')).strip()
        if qid:
            question_map[qid] = question
    return question_map


def get_question_by_id(job_id: str, question_id: str) -> Optional[Dict[str, Any]]:
    return get_job_question_map(job_id).get(str(question_id).strip())
