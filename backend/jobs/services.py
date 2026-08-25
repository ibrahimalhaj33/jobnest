"""
Job matching.

The recommendation score compares the skills on a seeker's resume against the
words in a job's title and description. There is no machine learning involved
and nothing is hidden: the endpoint reports which skills matched, so a
percentage can always be explained by pointing at the skills behind it.

How a skill is compared
-----------------------
A resume entry is first reduced to the terms worth searching for:

    "React.js"                          -> {react}
    "Node.js"                           -> {node}
    "Programming fundamentals (Java, C++)" -> {programming, fundamentals, java, c++}
    "Effective communication and teamwork" -> {communication, teamwork}

Framework suffixes are dropped, bracketed lists are pulled out as terms of
their own, and filler words are discarded. Matching is on whole words, so
"react" matches "React," but "java" does not match "javascript".

How much evidence a match needs depends on the entry. One that names a
technology — a single word such as "Python", or anything listed in brackets —
matches on one term. A longer description such as "Systems analysis and design"
needs two of its words, so a single broad word like "design" appearing in a
marketing role is not mistaken for the skill.

How the score is calculated
---------------------------
A job starts at 40 and gains 15 points for each matched skill, up to 99. Two
matched skills is a reasonable fit, four or more is a strong one. Scoring by
matches rather than by a percentage of the whole resume means a long skills
list is not punished for containing entries a given job does not need.
"""

import re

MIN_SCORE = 40
MAX_SCORE = 99
POINTS_PER_MATCH = 15

# Words too common or too vague to be evidence of a skill.
FILLER = {
    'and', 'or', 'the', 'with', 'for', 'of', 'in', 'to', 'a', 'an', 'on', 'at',
    'using', 'strong', 'effective', 'good', 'excellent', 'basic', 'advanced',
    'skills', 'ability', 'able', 'knowledge', 'experience', 'understanding',
    'fundamentals', 'quickly', 'well', 'new', 'other',
}

# Suffixes that name the same technology, so they are stripped before matching.
SUFFIXES = ('.js', '.jsx', '.ts', '.tsx', 'js')

WORD = re.compile(r'[a-z0-9+#]+')


def _job_terms(job):
    """Every distinct word in the job's title and description."""
    return set(WORD.findall(f'{job.title} {job.description}'.lower()))


def _clean(piece):
    """Normalise one word: drop a framework suffix and any punctuation."""
    term = piece.strip().strip('.')
    for suffix in SUFFIXES:
        if term.endswith(suffix) and len(term) > len(suffix):
            term = term[: -len(suffix)]
            break
    term = re.sub(r'[^a-z0-9+#]', '', term)
    return term if len(term) >= 3 and term not in FILLER else ''


def _skill_terms(skill):
    """
    Reduce one resume entry to two sets of terms.

    `named` holds terms that name a specific technology: the entry itself when
    it is a single word, plus anything listed in brackets. One of these
    appearing in a job is enough.

    `phrase` holds the words of a longer description. At least two of these
    must appear, so a single broad word such as "design" is not on its own
    treated as evidence of "Systems analysis and design".
    """
    text = skill.lower()

    bracketed = re.findall(r'[(\[]([^)\]]*)[)\]]', text)
    remainder = re.sub(r'[(\[][^)\]]*[)\]]', ' ', text).strip()

    named = set()
    for group in bracketed:
        for piece in group.split(','):
            if term := _clean(piece):
                named.add(term)

    words = [w for w in re.split(r'[\s/&,\-]+', remainder) if w]
    phrase = {term for w in words if (term := _clean(w))}

    # A one-word entry such as "React.js" or "Python" names a technology.
    if len(words) == 1 and phrase:
        named |= phrase
        phrase = set()

    return named, phrase


def _skill_matches(skill, job_terms):
    named, phrase = _skill_terms(skill)
    if named & job_terms:
        return True
    return len(phrase & job_terms) >= 2


def match_details(job, resume):
    """
    Return (score, matched_skills) for one job against one resume.

    Score is None when there is nothing to compare, so the interface can hide
    the badge rather than show a number that means nothing.
    """
    if resume is None:
        return None, []

    skills = resume.skill_list()
    if not skills:
        return None, []

    job_terms = _job_terms(job)
    matched = [skill for skill in skills if _skill_matches(skill, job_terms)]

    score = min(MAX_SCORE, MIN_SCORE + POINTS_PER_MATCH * len(matched))
    return score, matched


def calculate_match_score(job, resume):
    """The percentage alone, for callers that do not need the detail."""
    return match_details(job, resume)[0]


def rank_by_match(jobs, resume):
    """Attach the score and the matched skills to each job, best fit first."""
    for job in jobs:
        job.match_score, job.matched_skills = match_details(job, resume)

    # Jobs without a score keep their default newest-first order at the end.
    return sorted(
        jobs, key=lambda j: (j.match_score is None, -(j.match_score or 0))
    )
