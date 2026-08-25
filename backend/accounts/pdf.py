"""
Resume export.

Builds a PDF from a seeker's resume with ReportLab, so the file is produced on
the server and downloaded as a real PDF rather than relying on the browser's
print dialog.

The section order follows a conventional CV: education, experience, skills,
training, projects, languages, interests. A section is left out entirely when
its field is empty, so a half-filled resume still exports cleanly.

Three templates are offered, differing in layout rather than only typeface:

    classic  single column, centred header, rules under each heading
    modern   two columns, tinted sidebar carrying contact and skills
    compact  two columns, narrow sidebar on the right, tighter spacing
"""

import re
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

INK = colors.HexColor('#12141C')
MUTED = colors.HexColor('#5B5F52')
FAINT = colors.HexColor('#8B8F82')
BRAND_BLUE = colors.HexColor('#2049E0')
BRAND_GREEN = colors.HexColor('#14A866')
LINE = colors.HexColor('#DCDFD6')
TINT = colors.HexColor('#F5F6F2')

PAGE_WIDTH = A4[0]

TEMPLATES = {
    'classic': {
        'label': 'Classic',
        'description': 'Single column with a centred header. The usual CV layout.',
        'layout': 'single',
        'sidebar': None,
        'sidebar_tint': False,
        'heading_font': 'Helvetica-Bold',
        'body_font': 'Helvetica',
        'accent': INK,
        'rule_under_heading': True,
        'name_size': 20,
        'body_size': 10,
        'margin': 18,
    },
    'modern': {
        'label': 'Modern',
        'description': 'Two columns with a tinted sidebar for contact and skills.',
        'layout': 'two_column',
        'sidebar': 'left',
        'sidebar_tint': True,
        'heading_font': 'Helvetica-Bold',
        'body_font': 'Helvetica',
        'accent': BRAND_GREEN,
        'rule_under_heading': False,
        'name_size': 22,
        'body_size': 10,
        'margin': 16,
    },
    'compact': {
        'label': 'Compact',
        'description': 'Two columns, tighter spacing, fits more on a page.',
        'layout': 'two_column',
        'sidebar': 'right',
        'sidebar_tint': False,
        'heading_font': 'Helvetica-Bold',
        'body_font': 'Helvetica',
        'accent': BRAND_BLUE,
        'rule_under_heading': False,
        'name_size': 17,
        'body_size': 9,
        'margin': 14,
    },
}

DEFAULT_TEMPLATE = 'classic'


def _escape(text):
    """Paragraph treats its input as markup, so angle brackets must be escaped."""
    return (
        str(text)
        .replace('&', '&amp;')
        .replace('<', '&lt;')
        .replace('>', '&gt;')
    )


def _smart_title(text):
    """Capitalise a value the user typed entirely in lower case, leave the rest."""
    text = (text or '').strip()
    return text.title() if text and text == text.lower() else text


def _lines(text):
    """Split a field into non-empty lines, one per bullet."""
    return [line.strip() for line in (text or '').split('\n') if line.strip()]


def _blocks(text):
    """
    Split a field into entries separated by a blank line.

    Used for education, where each entry is several lines: the qualification,
    then the institution, grade and dates beneath it.
    """
    raw = re.split(r'\n\s*\n', text or '')
    return [
        [line.strip() for line in block.split('\n') if line.strip()]
        for block in raw
        if block.strip()
    ]


def _experience_points(text):
    """
    Turn the free-text experience field into readable points.

    Each line becomes its own point. A single long paragraph is split on
    sentence endings instead, so pasted prose reads as a list rather than one
    dense block.
    """
    lines = _lines(text)
    if len(lines) > 1 or not lines:
        return lines

    single = lines[0]
    if len(single) <= 180:
        return [single]

    # Split after . ! or ? followed by whitespace. "Node.js" is unaffected
    # because the period there is not followed by a space.
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', single) if s.strip()] or [single]


def _styles(template):
    base = getSampleStyleSheet()
    size = template['body_size']
    accent = template['accent']
    centred = template['layout'] == 'single'

    return {
        'name': ParagraphStyle(
            'Name',
            parent=base['Title'],
            fontName=template['heading_font'],
            fontSize=template['name_size'],
            leading=template['name_size'] + 4,
            alignment=TA_CENTER if centred else TA_LEFT,
            textColor=INK,
            spaceAfter=2,
        ),
        'role': ParagraphStyle(
            'Role',
            parent=base['Normal'],
            fontName=template['body_font'],
            fontSize=size + 1,
            leading=size + 5,
            alignment=TA_CENTER if centred else TA_LEFT,
            textColor=accent,
            spaceAfter=4,
        ),
        'contactLine': ParagraphStyle(
            'ContactLine',
            parent=base['Normal'],
            fontName=template['body_font'],
            fontSize=size - 1,
            leading=size + 3,
            alignment=TA_CENTER if centred else TA_LEFT,
            textColor=MUTED,
        ),
        'heading': ParagraphStyle(
            'Heading',
            parent=base['Normal'],
            fontName=template['heading_font'],
            fontSize=size + 0.5,
            leading=size + 4,
            textColor=accent,
            spaceBefore=10,
            spaceAfter=3,
        ),
        'entryTitle': ParagraphStyle(
            'EntryTitle',
            parent=base['Normal'],
            fontName=template['heading_font'],
            fontSize=size,
            leading=size + 4,
            textColor=INK,
            spaceAfter=0.5,
        ),
        'entryDetail': ParagraphStyle(
            'EntryDetail',
            parent=base['Normal'],
            fontName=template['body_font'],
            fontSize=size - 0.5,
            leading=size + 3,
            textColor=MUTED,
        ),
        'body': ParagraphStyle(
            'Body',
            parent=base['Normal'],
            fontName=template['body_font'],
            fontSize=size,
            leading=size + 4.5,
            textColor=INK,
        ),
        'bullet': ParagraphStyle(
            'Bullet',
            parent=base['Normal'],
            fontName=template['body_font'],
            fontSize=size,
            leading=size + 4.5,
            textColor=INK,
            leftIndent=10,
            bulletIndent=1,
            spaceAfter=2.5,
        ),
        'sideLabel': ParagraphStyle(
            'SideLabel',
            parent=base['Normal'],
            fontName=template['heading_font'],
            fontSize=size - 2.5,
            leading=size,
            textColor=FAINT,
            spaceAfter=1,
        ),
        'sideValue': ParagraphStyle(
            'SideValue',
            parent=base['Normal'],
            fontName=template['body_font'],
            fontSize=size - 1,
            leading=size + 2.5,
            textColor=INK,
            spaceAfter=5,
        ),
        'skill': ParagraphStyle(
            'Skill',
            parent=base['Normal'],
            fontName=template['body_font'],
            fontSize=size - 1,
            leading=size + 2.5,
            textColor=INK,
            leftIndent=9,
            bulletIndent=1,
            spaceAfter=1.5,
        ),
    }


def _contact_items(resume):
    """The contact details worth printing, as (label, value) pairs."""
    user = resume.user
    profile = getattr(user, 'seeker_profile', None)

    items = [('Email', user.email)]
    if profile:
        if profile.phone:
            items.append(('Phone', profile.phone))
        if profile.location:
            items.append(('Location', profile.location))
        if profile.github_username:
            items.append(('GitHub', f'github.com/{profile.github_username}'))
        if profile.linkedin_url:
            items.append(
                ('LinkedIn', profile.linkedin_url.replace('https://', '').replace('www.', ''))
            )
    return items


def _heading(text, style, template):
    """A section heading, optionally underlined by a rule."""
    flowables = [Paragraph(' '.join(text.upper()), style['heading'])]
    if template['rule_under_heading']:
        flowables.append(HRFlowable(width='100%', thickness=0.6, color=LINE))
        flowables.append(Spacer(1, 5))
    return flowables


def _bullets(items, style):
    return [Paragraph(_escape(item), style['bullet'], bulletText='•') for item in items]


def _education_entries(text, style):
    """Each entry: a bold qualification followed by its details."""
    flowables = []
    for block in _blocks(text):
        flowables.append(Paragraph(_escape(block[0]), style['entryTitle']))
        for detail in block[1:]:
            flowables.append(Paragraph(_escape(detail), style['entryDetail']))
        flowables.append(Spacer(1, 6))
    return flowables


def _section(title, flowables, style, template):
    """A heading plus its content, or nothing when the content is empty."""
    if not flowables:
        return []
    return _heading(title, style, template) + flowables


def _build_header(resume, style, template):
    user = resume.user
    story = [
        Paragraph(_escape(_smart_title(resume.full_name or user.full_name)), style['name'])
    ]

    if resume.job_title:
        story.append(Paragraph(_escape(_smart_title(resume.job_title)), style['role']))

    if template['layout'] == 'single':
        # Contacts sit under the name, two per line so they stay readable.
        items = _contact_items(resume)
        for i in range(0, len(items), 2):
            pair = items[i:i + 2]
            story.append(
                Paragraph(
                    _escape(
                        '     '.join(f'{label}: {value}' for label, value in pair)
                    ),
                    style['contactLine'],
                )
            )

    story.append(Spacer(1, 7))
    story.append(HRFlowable(width='100%', thickness=1.1, color=template['accent']))
    return story


def _content_sections(resume, style, template, include_skills=True):
    """Every section except the contact block, in conventional CV order."""
    story = []
    story += _section('Education', _education_entries(resume.education, style), style, template)
    story += _section(
        'Experience', _bullets(_experience_points(resume.experience), style), style, template
    )

    if include_skills:
        skills = resume.skill_list()
        story += _section(
            'Skills',
            _bullets([s.title() for s in skills], style) if skills else [],
            style,
            template,
        )

    story += _section(
        'Training and Courses', _bullets(_lines(resume.training), style), style, template
    )
    story += _section('Projects', _bullets(_lines(resume.projects), style), style, template)
    story += _section('Languages', _bullets(_lines(resume.languages), style), style, template)
    story += _section(
        'Interests', _bullets(_lines(resume.interests), style), style, template
    )
    return story


def _build_sidebar(resume, style, template):
    story = _heading('Contact', style, template)
    for label, value in _contact_items(resume):
        story.append(Paragraph(_escape(label.upper()), style['sideLabel']))
        story.append(Paragraph(_escape(value), style['sideValue']))

    skills = resume.skill_list()
    if skills:
        story += _heading('Skills', style, template)
        story += [
            Paragraph(_escape(skill.title()), style['skill'], bulletText='•')
            for skill in skills
        ]
    return story


def _two_column_body(resume, style, template):
    margin = template['margin'] * mm
    usable = PAGE_WIDTH - (margin * 2)
    side_width = usable * (0.32 if template['sidebar'] == 'right' else 0.34)
    main_width = usable - side_width

    # Skills live in the sidebar in this layout, so they are not repeated.
    main = _content_sections(resume, style, template, include_skills=False)
    side = _build_sidebar(resume, style, template)

    if template['sidebar'] == 'left':
        row, widths, side_col = [[side, main]], [side_width, main_width], 0
    else:
        row, widths, side_col = [[main, side]], [main_width, side_width], 1

    pad = 8
    table = Table(row, colWidths=widths, hAlign='LEFT')
    table_style = [
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), pad),
        ('BOTTOMPADDING', (0, 0), (-1, -1), pad),
        ('LEFTPADDING', (0, 0), (-1, -1), pad),
        ('RIGHTPADDING', (0, 0), (-1, -1), pad),
    ]

    if template['sidebar_tint']:
        table_style.append(('BACKGROUND', (side_col, 0), (side_col, 0), TINT))
    else:
        # A hairline keeps the columns apart when there is no tint.
        edge = 'LINEBEFORE' if side_col == 1 else 'LINEAFTER'
        table_style.append((edge, (side_col, 0), (side_col, 0), 0.5, LINE))

    table.setStyle(TableStyle(table_style))
    return [table]


def build_resume_pdf(resume, template_name=DEFAULT_TEMPLATE):
    """Return the resume as PDF bytes, laid out with the chosen template."""
    template = TEMPLATES.get(template_name, TEMPLATES[DEFAULT_TEMPLATE])
    style = _styles(template)
    margin = template['margin'] * mm

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=f'{resume.full_name or resume.user.full_name} - Resume',
        author='JobNest',
    )

    story = _build_header(resume, style, template)
    if template['layout'] == 'two_column':
        story += _two_column_body(resume, style, template)
    else:
        story += _content_sections(resume, style, template)

    # A resume with nothing but a name should still produce a usable file.
    if len(story) <= 3:
        story.append(Spacer(1, 12))
        story.append(
            Paragraph(
                'This resume is empty. Fill in the resume builder and export again.',
                style['body'],
            )
        )

    document.build(story)
    return buffer.getvalue()
