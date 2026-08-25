"""
Grading for skill assessments.

Answers are checked on the server, because the correct choice is never sent to
the browser. A result carries the score, which questions were wrong, and a
suggestion of what to study next.
"""

from .models import Course

PASS_MARK = 70


def grade_attempt(assessment, answers):
    """
    Grade a map of {question_id: choice_id} against an assessment.

    Returns the score, the per-question outcome, and any question left
    unanswered. Choices that do not belong to the assessment are ignored, so a
    crafted request cannot inflate a score.
    """
    questions = list(assessment.questions.prefetch_related('choices'))
    correct_choice_by_question = {}
    for question in questions:
        correct = next((c for c in question.choices.all() if c.is_correct), None)
        correct_choice_by_question[question.id] = correct

    results = []
    correct_count = 0

    for question in questions:
        chosen_id = answers.get(question.id)
        correct_choice = correct_choice_by_question[question.id]

        # Only accept a choice that actually belongs to this question.
        chosen = next(
            (c for c in question.choices.all() if c.id == chosen_id), None
        )
        is_correct = bool(chosen and correct_choice and chosen.id == correct_choice.id)
        if is_correct:
            correct_count += 1

        results.append(
            {
                'question_id': question.id,
                'question': question.text,
                'your_answer': chosen.text if chosen else None,
                'correct_answer': correct_choice.text if correct_choice else None,
                'is_correct': is_correct,
                'explanation': question.explanation,
            }
        )

    total = len(questions)
    score = round(correct_count / total * 100) if total else 0

    return {
        'score': score,
        'correct_count': correct_count,
        'total_questions': total,
        'passed': score >= PASS_MARK,
        'results': results,
    }


def build_suggestions(assessment, score, results):
    """Turn a result into advice: what to review, and which courses to take."""
    suggestions = []

    if score >= 90:
        suggestions.append(
            f'Excellent result. Add {assessment.skill_area} to your resume so it '
            f'counts towards your job match score.'
        )
    elif score >= PASS_MARK:
        suggestions.append(
            f'You passed. Review the questions you missed to strengthen your '
            f'{assessment.skill_area}.'
        )
    else:
        suggestions.append(
            f'Your {assessment.skill_area} needs more practice. Focus on the '
            f'topics below before applying to roles that require it.'
        )

    missed = [r['question'] for r in results if not r['is_correct']]
    if missed:
        suggestions.append(f'Topics to review: {len(missed)} of {len(results)} questions.')

    # Point at real courses covering the same skill area.
    related = Course.objects.filter(is_active=True).filter(
        title__icontains=assessment.skill_area
    )[:3]
    if not related:
        related = Course.objects.filter(is_active=True)[:2]

    return {
        'messages': suggestions,
        'recommended_courses': [
            {'id': c.id, 'title': c.title, 'provider': c.provider} for c in related
        ],
    }
