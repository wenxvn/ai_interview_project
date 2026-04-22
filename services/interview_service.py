import random
import time
from typing import Dict, Any, List, Optional

from services.question_bank import get_question_by_id, load_job_question_bank

QUESTION_TYPES = ['choice', 'judge', 'short_answer']


def get_default_state() -> Dict[str, Any]:
    return {
        'current_job': None,
        'answer_type': '文本作答',
        'question_counts': {
            'choice': 2,
            'judge': 1,
            'short_answer': 1,
        },
        'selected_question_ids': [],
        'current_index': 0,
        'current_prompt_text': '',
        'awaiting_follow_up': False,
        'answered_count': 0,
        'answer_statuses': [],
        'answer_is_correct': [],
        'started_at': None,
        'chat_log': [],
        'history': [],
        'last_report': None,
    }


def normalize_state(state: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    normalized = get_default_state()
    if isinstance(state, dict):
        normalized.update(state)

    legacy_questions = normalized.get('questions', [])
    if not normalized.get('selected_question_ids') and isinstance(legacy_questions, list):
        legacy_ids: List[str] = []
        for item in legacy_questions:
            if isinstance(item, dict) and item.get('id'):
                legacy_ids.append(str(item['id']))
            elif item:
                legacy_ids.append(str(item))
        normalized['selected_question_ids'] = legacy_ids

    question_ids = normalized.get('selected_question_ids', [])
    if not isinstance(question_ids, list):
        question_ids = []
    normalized['selected_question_ids'] = [str(qid) for qid in question_ids if str(qid).strip()]

    total_questions = len(normalized['selected_question_ids'])

    statuses = normalized.get('answer_statuses', [])
    if not isinstance(statuses, list):
        statuses = []
    if len(statuses) < total_questions:
        statuses = statuses + ['unanswered'] * (total_questions - len(statuses))
    elif len(statuses) > total_questions:
        statuses = statuses[:total_questions]
    normalized['answer_statuses'] = statuses

    correctness = normalized.get('answer_is_correct', [])
    if not isinstance(correctness, list):
        correctness = []
    if len(correctness) < total_questions:
        correctness = correctness + [None] * (total_questions - len(correctness))
    elif len(correctness) > total_questions:
        correctness = correctness[:total_questions]
    normalized['answer_is_correct'] = correctness

    answered_count = sum(1 for status in statuses if status and status != 'unanswered')
    normalized['answered_count'] = min(total_questions, max(0, int(normalized.get('answered_count', answered_count) or 0)))
    if normalized['answered_count'] < answered_count:
        normalized['answered_count'] = answered_count

    current_index = int(normalized.get('current_index', 0) or 0)
    if current_index < 0:
        current_index = 0
    if total_questions == 0:
        current_index = 0
    elif current_index > total_questions:
        current_index = total_questions
    normalized['current_index'] = current_index

    history = normalized.get('history', [])
    if not isinstance(history, list):
        history = []
    normalized['history'] = history

    if normalized.get('last_report') is None and history:
        normalized['last_report'] = history[-1]

    normalized['current_prompt_text'] = str(normalized.get('current_prompt_text', '') or '')
    normalized['awaiting_follow_up'] = bool(normalized.get('awaiting_follow_up', False))
    normalized['chat_log'] = normalized.get('chat_log', []) if isinstance(normalized.get('chat_log', []), list) else []

    return normalized


def get_total_questions(state: Dict[str, Any]) -> int:
    return len(normalize_state(state).get('selected_question_ids', []))


def get_current_question(state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    normalized = normalize_state(state)
    question_ids = normalized.get('selected_question_ids', [])
    current_index = normalized.get('current_index', 0)
    if not question_ids or current_index < 0 or current_index >= len(question_ids):
        return None
    return get_question_by_id(normalized.get('current_job'), question_ids[current_index])


def get_question_records_view(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    normalized = normalize_state(state)
    records: List[Dict[str, Any]] = []
    job = normalized.get('current_job')

    for index, question_id in enumerate(normalized.get('selected_question_ids', [])):
        question = get_question_by_id(job, question_id) or {}
        records.append(
            {
                'number': index + 1,
                'id': question_id,
                'type': question.get('type', 'short_answer'),
                'status': normalized.get('answer_statuses', ['unanswered'])[index],
            }
        )

    return records


def _pick_question_ids_by_type(question_bank: List[Dict[str, Any]], counts: Dict[str, int]) -> List[str]:
    selected_ids: List[str] = []
    for q_type in QUESTION_TYPES:
        type_questions = [q for q in question_bank if q.get('type') == q_type and q.get('id')]
        random.shuffle(type_questions)
        selected_ids.extend([str(q['id']) for q in type_questions[:counts.get(q_type, 0)]])
    random.shuffle(selected_ids)
    return selected_ids


def _append_chat_log(state: Dict[str, Any], role: str, content: str, q_type: str, is_follow_up: bool = False) -> None:
    logs = state.get('chat_log', [])
    logs.append(
        {
            'role': role,
            'content': content,
            'type': q_type,
            'is_follow_up': is_follow_up,
        }
    )
    state['chat_log'] = logs[-24:]


def prepare_interview(
    state: Dict[str, Any],
    job: str,
    answer_type: str,
    choice_count: int,
    judge_count: int,
    short_answer_count: int,
):
    state = normalize_state(state)
    state['current_job'] = job
    state['answer_type'] = answer_type
    state['question_counts'] = {
        'choice': choice_count,
        'judge': judge_count,
        'short_answer': short_answer_count,
    }

    question_bank = load_job_question_bank(job)
    selected_question_ids = _pick_question_ids_by_type(question_bank, state['question_counts'])
    first_question = get_question_by_id(job, selected_question_ids[0]) if selected_question_ids else None

    state['selected_question_ids'] = selected_question_ids
    state['answer_statuses'] = ['unanswered'] * len(selected_question_ids)
    state['answer_is_correct'] = [None] * len(selected_question_ids)
    state['current_index'] = 0
    state['answered_count'] = 0
    state['awaiting_follow_up'] = False
    state['current_prompt_text'] = first_question.get('question', '') if first_question else ''
    state['started_at'] = int(time.time())
    state['chat_log'] = []
    state['last_report'] = None

    if first_question:
        _append_chat_log(state, 'assistant', first_question.get('question', ''), first_question.get('type', 'short_answer'))

    return state


def _should_follow_up(question: Dict[str, Any], answer: str, state: Dict[str, Any]) -> bool:
    if question.get('type') != 'short_answer':
        return False
    if state.get('awaiting_follow_up'):
        return False
    if len(answer.strip()) >= 60:
        return False
    return True


def _finalize_answer(state: Dict[str, Any], question: Dict[str, Any], answer: str) -> None:
    index = state.get('current_index', 0)
    statuses = state.get('answer_statuses', [])
    correctness = state.get('answer_is_correct', [])
    if index < 0 or index >= len(statuses):
        return

    correctness[index] = None
    if question.get('type') == 'choice':
        is_correct = answer == str(question.get('answer', '')).strip()
        statuses[index] = 'correct' if is_correct else 'wrong'
        correctness[index] = is_correct
    elif question.get('type') == 'judge':
        expected = str(question.get('answer', '')).strip().lower()
        actual = answer.strip().lower()
        is_correct = actual == expected
        statuses[index] = 'correct' if is_correct else 'wrong'
        correctness[index] = is_correct
    else:
        statuses[index] = 'answered'

    state['answer_statuses'] = statuses
    state['answer_is_correct'] = correctness
    state['answered_count'] = min(get_total_questions(state), state.get('answered_count', 0) + 1)


def submit_answer_and_advance(state: Dict[str, Any], answer: str):
    state = normalize_state(state)
    current_q = get_current_question(state)
    if not current_q:
        return {'state': state, 'finished': True}

    cleaned_answer = answer.strip() or '（未作答）'
    _append_chat_log(
        state,
        'user',
        cleaned_answer if len(cleaned_answer) <= 180 else (cleaned_answer[:177] + '...'),
        current_q.get('type', 'short_answer'),
        state.get('awaiting_follow_up', False),
    )

    if _should_follow_up(current_q, cleaned_answer, state):
        follow_up_list = current_q.get('follow_up', [])
        follow_up_text = follow_up_list[0] if follow_up_list else '请你再补充说明一下。'
        state['awaiting_follow_up'] = True
        state['current_prompt_text'] = follow_up_text
        _append_chat_log(state, 'assistant', follow_up_text, current_q.get('type', 'short_answer'), True)
        return {'state': state, 'finished': False}

    _finalize_answer(state, current_q, cleaned_answer)
    state['awaiting_follow_up'] = False
    state['current_index'] = state.get('current_index', 0) + 1

    next_q = get_current_question(state)
    if not next_q:
        state['current_prompt_text'] = ''
        return {'state': state, 'finished': True}

    state['current_prompt_text'] = next_q.get('question', '')
    _append_chat_log(state, 'assistant', next_q.get('question', ''), next_q.get('type', 'short_answer'))
    return {'state': state, 'finished': False}
