#!/usr/bin/env python3
"""Build the 45-minute workshop deck from the Engineering Managers Handbook.

Design system reuses the book's own palette (teal / ochre / cream, taken from
the cover illustration) so the deck reads as part of the same artifact.
"""
import copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

# ---------------------------------------------------------------- palette ----
CREAM      = "FAF7F0"
CARD       = "F0EADE"
WHITE      = "FFFFFF"
INK        = "132A30"
TEAL       = "175C6A"
TEAL_LT    = "2E7C89"
TEAL_PALE  = "BFD8DC"
OCHRE      = "D99B2B"
OCHRE_PALE = "F6E4BE"
RED        = "B23A2E"
MUTED      = "6E7B7E"
HAIRLINE   = "DCD5C6"

HEAD = "Helvetica Neue"
BODY = "Helvetica Neue"

SW, SH = 13.333, 7.5
ML, MR = 0.9, 0.9
CW = SW - ML - MR                     # content width 11.533
FOOT = "Engineering Management: The First Dirty Dozen  ·  Workshop"

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]


# ---------------------------------------------------------------- helpers ----
def slide(bg=CREAM):
    s = prs.slides.add_slide(BLANK)
    fill = s.background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(bg)
    return s


def _track(run, spc):
    """Character spacing, in 1/100 pt (python-pptx has no API for it)."""
    run.font._rPr.set("spc", str(int(spc * 100)))


def tb(s, l, t, w, h, anchor=MSO_ANCHOR.TOP):
    box = s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    return tf


def para(tf, text, size=16, color=INK, bold=False, italic=False, font=BODY,
         first=False, space_before=0, space_after=8, spacing=1.2, align=PP_ALIGN.LEFT,
         track=0, caps=False):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_before = Pt(space_before)
    p.space_after = Pt(space_after)
    p.line_spacing = spacing
    r = p.add_run()
    r.text = text.upper() if caps else text
    f = r.font
    f.name = font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = RGBColor.from_string(color)
    if track:
        _track(r, track)
    return p


def _flat(sh):
    """Drop the theme <p:style> so shapes render flat (no theme shadow/line)."""
    st = sh._element.find(qn('p:style'))
    if st is not None:
        sh._element.remove(st)
    sh.shadow.inherit = False
    return sh


def line(s, l, t, w, color=HAIRLINE, h=0.014):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = RGBColor.from_string(color)
    sh.line.fill.background()
    return _flat(sh)


def rect(s, l, t, w, h, fill=CARD, radius=None, line_color=None):
    shape = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sh = s.shapes.add_shape(shape, Inches(l), Inches(t), Inches(w), Inches(h))
    if radius:
        sh.adjustments[0] = radius
    if fill:
        sh.fill.solid()
        sh.fill.fore_color.rgb = RGBColor.from_string(fill)
    else:
        sh.fill.background()
    if line_color:
        sh.line.color.rgb = RGBColor.from_string(line_color)
        sh.line.width = Pt(1)
    else:
        sh.line.fill.background()
    sh.text_frame.text = ""
    return _flat(sh)


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


def header(s, kicker, title, dark=False, title_size=33):
    """Hairline + kicker + title. Returns the y where body content may start."""
    line_col = TEAL_LT if dark else HAIRLINE
    line(s, ML, 0.56, CW, color=line_col)
    tf = tb(s, ML, 0.74, CW, 0.3)
    para(tf, kicker, size=11.5, color=OCHRE if dark else TEAL, bold=True,
         first=True, space_after=0, track=1.4, caps=True)
    y = 1.12
    tf2 = tb(s, ML, y, CW, 0.9)
    para(tf2, title, size=title_size, color=CREAM if dark else INK, bold=True,
         first=True, space_after=0, spacing=1.0)
    return 2.16


def footer(s, n, dark=False):
    c = TEAL_PALE if dark else MUTED
    tf = tb(s, ML, 7.03, CW * 0.7, 0.3)
    para(tf, FOOT, size=8.5, color=c, first=True, space_after=0, track=0.6)
    tf2 = tb(s, SW - MR - 1.0, 7.03, 1.0, 0.3)
    para(tf2, str(n), size=8.5, color=c, first=True, space_after=0,
         align=PP_ALIGN.RIGHT)


N = [1]          # the title slide is unnumbered, so content numbering starts at 2


def content_slide(kicker, title, dark=False, title_size=33, numbered=True):
    s = slide(INK if dark else CREAM)
    y = header(s, kicker, title, dark=dark, title_size=title_size)
    if numbered:
        N[0] += 1
        footer(s, N[0], dark=dark)
    return s, y


def bullets(s, y, items, size=15.5, width=CW, color=INK, bullet_color=OCHRE,
            gap=13, spacing=1.24, left=None):
    """items: list of (text) or (text, sub) tuples -> a dot-lead list."""
    l = ML if left is None else left
    tf = tb(s, l, y, width, SH - y - 0.55)
    first = True
    for it in items:
        text, sub = (it, None) if isinstance(it, str) else it
        p = para(tf, "—  " + text, size=size, color=color, first=first,
                 space_after=3 if sub else gap, spacing=spacing)
        p.runs[0].font.color.rgb = RGBColor.from_string(color)
        if sub:
            para(tf, "     " + sub, size=size - 3, color=MUTED, space_after=gap,
                 spacing=1.2)
        first = False
    return tf


def cards(s, y, items, cols=None, height=1.5, gap=0.26, fill=CARD,
          head_color=TEAL, body_size=12.5, head_size=15, body_color=INK):
    """items: list of (heading, body). Lays out a row-grid of cards."""
    n = len(items)
    cols = cols or n
    w = (CW - gap * (cols - 1)) / cols
    rows = [items[i:i + cols] for i in range(0, n, cols)]
    yy = y
    for r in rows:
        for c, (h, b) in enumerate(r):
            x = ML + c * (w + gap)
            rect(s, x, yy, w, height, fill=fill)
            line(s, x, yy, 0.5, color=OCHRE, h=0.05)
            tf = tb(s, x + 0.28, yy + 0.3, w - 0.56, height - 0.5)
            para(tf, h, size=head_size, color=head_color, bold=True, first=True,
                 space_after=6, spacing=1.1)
            para(tf, b, size=body_size, color=body_color, space_after=0, spacing=1.24)
        yy += height + 0.22
    return yy


def table(s, y, rows, col_w=None, head=True, size=13, height=None,
          row_h=0.62, head_h=0.5):
    n = len(rows[0])
    col_w = col_w or [CW / n] * n
    rect(s, ML, y, sum(col_w), head_h if head else row_h, fill=TEAL)
    x = ML
    for i, cell in enumerate(rows[0]):
        tf = tb(s, x + 0.22, y, col_w[i] - 0.44, head_h, anchor=MSO_ANCHOR.MIDDLE)
        para(tf, cell, size=size - 1.5, color=CREAM, bold=True, first=True,
             space_after=0, caps=True, track=1.0)
        x += col_w[i]
    yy = y + (head_h if head else 0)
    for r, row in enumerate(rows[1:]):
        h = row_h if height is None else height[r]
        rect(s, ML, yy, sum(col_w), h, fill=CARD if r % 2 == 0 else None)
        x = ML
        for i, cell in enumerate(row):
            tf = tb(s, x + 0.22, yy, col_w[i] - 0.44, h, anchor=MSO_ANCHOR.MIDDLE)
            bold = i == 0
            para(tf, cell, size=size, color=TEAL if bold else INK, bold=bold,
                 first=True, space_after=0, spacing=1.15)
            x += col_w[i]
        yy += h
    return yy


def exercise(s, title, body, mins):
    """Full-width ochre exercise band."""
    s2, y = content_slide("Exercise", title)
    rect(s2, ML, y - 0.06, 1.35, 0.42, fill=OCHRE)
    tfm = tb(s2, ML, y + 0.03, 1.35, 0.3)
    para(tfm, f"{mins} MIN", size=13, color=CREAM, bold=True, first=True,
         space_after=0, align=PP_ALIGN.CENTER, track=0.8)
    return s2, y


def divider(num, title, sub):
    s = slide(TEAL)
    tf = tb(s, ML, 0.9, 3.0, 1.6)
    para(tf, num, size=88, color=TEAL_LT, bold=True, first=True, space_after=0)
    line(s, ML, 4.9, 1.5, color=OCHRE, h=0.06)
    tf2 = tb(s, ML, 5.1, CW * 0.86, 1.35)
    para(tf2, title, size=42, color=CREAM, bold=True, first=True, space_after=0,
         spacing=1.0)
    tf3 = tb(s, ML, 6.42, CW * 0.82, 0.6)
    para(tf3, sub, size=14, color=TEAL_PALE, first=True, space_after=0, spacing=1.25)
    N[0] += 1
    footer(s, N[0], dark=True)
    return s


def statement(title, sub=None, sub2=None, size=40):
    s = slide(INK)
    line(s, ML, 2.35, 1.5, color=OCHRE, h=0.06)
    tf = tb(s, ML, 2.7, CW * 0.9, 2.2)
    para(tf, title, size=size, color=CREAM, bold=True, first=True, space_after=0,
         spacing=1.06)
    if sub:
        tf2 = tb(s, ML, 5.0, CW * 0.72, 1.6)
        para(tf2, sub, size=15, color=TEAL_PALE, first=True, space_after=10,
             spacing=1.3)
        if sub2:
            para(tf2, sub2, size=15, color=TEAL_PALE, space_after=0, spacing=1.3)
    N[0] += 1
    footer(s, N[0], dark=True)
    return s


# ============================================================ SLIDE 1 ========
s = slide(TEAL)
s.shapes.add_picture("cover.png", Inches(SW - 7.5), 0, Inches(7.5), Inches(7.5))
tf = tb(s, ML, 1.35, 5.0, 0.3)
para(tf, "A 45-minute workshop", size=12, color=OCHRE, bold=True, first=True,
     space_after=0, track=1.4, caps=True)
tf2 = tb(s, ML, 1.75, 5.1, 3.0)
para(tf2, "Engineering Management:", size=34, color=CREAM, bold=True, first=True,
     space_after=2, spacing=1.0)
para(tf2, "The First Dirty Dozen", size=34, color=CREAM, bold=True, space_after=0,
     spacing=1.0)
line(s, ML, 3.95, 1.5, color=OCHRE, h=0.06)
tf3 = tb(s, ML, 4.25, 4.9, 1.7)
para(tf3, "What the job actually is, what the first 90 days ask of you, and the "
          "weekly mechanics that compound into a team people stay on.",
     size=14, color=TEAL_PALE, first=True, space_after=0, spacing=1.35)
tf4 = tb(s, ML, 6.55, 4.9, 0.6)
para(tf4, "Based on the handbook by Marco Sanvido", size=10.5, color=TEAL_PALE,
     first=True, space_after=2)
para(tf4, "github.com/msanvido/eng-managers-handbook", size=10.5, color=OCHRE,
     space_after=0)
notes(s, "2 min | Welcome. Set the contract for the session: this is a conversation, "
         "not a lecture. Three exercises, interruptions welcome. Source is a short "
         "handbook written for first-line EMs at 0-50 engineer startups — everything "
         "today comes from it.")

# ============================================================ SLIDE 2 ========
s, y = content_slide("Agenda", "How the next 45 minutes run", title_size=31)
rows = [
    ["Time", "Block", "What you leave with"],
    ["0–3", "The one rule", "The frame the whole deck hangs on"],
    ["3–11", "I. What the job is", "The multiplier shift, the four postures, the bar you set"],
    ["11–20", "II. Your first 90 days", "A 30/60/90 plan and the six mistakes that don't walk back"],
    ["20–30", "III. The weekly mechanics", "Strength maps, honest signal, the conversation you're avoiding"],
    ["30–38", "IV. Leverage", "Delegation levels, and communicating in three directions"],
    ["38–43", "V. The AI era", "What changed, what didn't, and three things your org needs by name"],
    ["43–45", "Close", "Five things to take back to your team on Monday"],
]
table(s, y - 0.05, rows, col_w=[1.35, 3.4, CW - 4.75], row_h=0.5, head_h=0.45, size=12.5)
tf = tb(s, ML, 6.2, CW, 0.4)
para(tf, "Three exercises are marked  —  they are the part that sticks. "
         "Interrupt me at any point.", size=13, color=TEAL, bold=True, first=True,
     space_after=0)
notes(s, "1 min | Read the timings out loud — people hold you to them. Say that the "
         "exercises are the point and you would rather cut a slide than an exercise.")

# ============================================================ SLIDE 3 ========
statement("You lead people. You manage things.",
          "Not the other way around. If you remember one sentence from today, make it this one.",
          "Everything else — the 1:1s, the roadmaps, the on-call rota, the budget — is "
          "downstream of getting that order right.", size=42)
notes(s, "1 min | Land this hard. Most new managers invert it: they manage people "
         "(status, tickets, attendance) and lead nothing. Ask the room: which way "
         "round does your calendar say you have it?")

# ============================================================ PART I ========
divider("I", "What the job actually is",
        "The multiplier shift, the four postures you rotate through, and the bar "
        "your team reads every day.")
notes(s, "Transition | Part I is short: three ideas. Everything else in the deck "
         "assumes them.")

# --- the job in one sentence
s, y = content_slide("Part I · Foundations", "The job, in one sentence", title_size=32)
tf = tb(s, ML, y - 0.08, CW, 0.4)
para(tf, "Your job is to help your direct reports do three things. That's it.",
     size=16, color=MUTED, first=True, space_after=0)
cards(s, y + 0.55, [
    ("Have impact", "Ship real outcomes. Not activity, not tickets closed — "
                    "outcomes the business can point at."),
    ("Learn and grow", "Every quarter should leave them closer to the engineer "
                       "they want to become."),
    ("Feel engaged, safe and reasonably happy", "Doing it. This is not a soft "
     "goal — it is the leading indicator for the other two."),
], height=2.6, head_size=16, body_size=13)
tf = tb(s, ML, 6.35, CW, 0.4)
para(tf, "Everything else in the job is in service of one of those three.",
     size=12.5, color=TEAL, italic=True, first=True, space_after=0)
notes(s, "2 min | Note the order of ambition: impact, growth, engagement. Ask which "
         "one their current 1:1s actually talk about. Usually it's the first, and "
         "sometimes only the first.")

# --- four postures
s, y = content_slide("Part I · Foundations", "Four postures you rotate through all day",
                     title_size=32)
cards(s, y - 0.02, [
    ("Coach", "Ask the question that makes them think more strategically. "
              "Resist solving it for them."),
    ("Role model", "You set the climate. They model your habits, your mood and "
                   "your values before they model your values doc."),
    ("Multiplier", "An IC succeeds when they get the result. You succeed when each "
                   "report gets results — the hardest shift in the job."),
    ("Cheerleader", "Most engineering work is invisible. Someone has to make it "
                    "visible and celebrate it."),
], cols=2, height=1.85, head_size=16, body_size=13)
tf = tb(s, ML, 6.3, CW, 0.5)
para(tf, "Strip away the titles and the Slack noise and it's these four, all day.",
     size=12.5, color=TEAL, italic=True, first=True, space_after=0)
notes(s, "2 min | Spend most of this on Multiplier — it is the one new managers get "
         "wrong. If you came from a senior IC seat, your instinct is still 'give me "
         "the hard one'.")

# --- doer -> multiplier
s, y = content_slide("Part I · Foundations", "The hardest shift: from doer to multiplier",
                     title_size=30)
rows = [
    ["What made you a great IC", "What makes you a good manager"],
    ["You are successful when you get the result", "You are successful when each of your reports gets results"],
    ["Your output is the work", "Your output is the team's capacity to do the work"],
    ["You solve the hard problem", "You help the team solve it — even when it's slower"],
    ["You are the deepest technical voice", "You are the best question in the room"],
    ["Being needed feels like progress", "Being needed is the failure mode"],
]
table(s, y - 0.05, rows, col_w=[CW / 2, CW / 2], row_h=0.72, head_h=0.5, size=13)
notes(s, "2 min | This is the slide to linger on. 'Being needed feels like progress' "
         "is the trap: a manager whose team cannot ship without them has not built "
         "capacity, they have created a bottleneck with their name on it.")

# --- four things
s, y = content_slide("Part I · Foundations", "Four things that make everything else work",
                     title_size=32)
cards(s, y - 0.02, [
    ("Consistency", "Your decisions match your stated values. Inconsistency erodes "
                    "trust far more than any single bad call."),
    ("Fairness", "Merit and evidence. People forgive tough calls; they do not "
                 "forgive favouritism."),
    ("Empathy, and real openness", "Listen actively. Say \"you were right, I was "
                                   "wrong\" — out loud, when it's true."),
    ("Integrity", "Boring to write about, non-negotiable in practice. Once people "
                  "decide you can't be trusted, it's only a question of time."),
], cols=2, height=1.85, head_size=16, body_size=13)
tf = tb(s, ML, 6.3, CW, 0.5)
para(tf, "Management does not require being liked. It does require these four — "
         "and no leadership style rescues you without them.",
     size=12.5, color=TEAL, italic=True, first=True, space_after=0)
notes(s, "1.5 min | Fast. The point: style is optional, these are not. If you take "
         "one: consistency. Teams forgive a bad decision, they don't forgive a "
         "manager who is a different person on different days.")

# --- the bar
s, y = content_slide("Part I · Foundations",
                     "Your culture is the worst behaviour you're willing to tolerate",
                     title_size=29)
tf = tb(s, ML, y - 0.06, CW, 0.5)
para(tf, "Every shortcut you ignore, every interruption you allow, every low-effort "
         "PR you merge without comment — that is your bar. Your team reads it more "
         "clearly than any values doc.", size=15, color=INK, first=True, space_after=0,
     spacing=1.3)
tf2 = tb(s, ML, y + 0.95, CW, 0.4)
para(tf2, "THE THREE SYMPTOMS I SEE MOST IN DYSFUNCTIONAL TEAMS",
     size=11, color=TEAL, bold=True, first=True, space_after=0, track=1.2)
cards(s, y + 1.45, [
    ("\"I don't know who is accountable.\"", "Fix ownership before you fix anything else."),
    ("\"My teammates don't trust each other.\"", "Usually a behaviour you've been tolerating."),
    ("\"Our purpose and priorities are unclear.\"", "Clarity is your job, not theirs to infer."),
], cols=3, height=1.75, head_size=14.5, body_size=12.5)
tf3 = tb(s, ML, 6.4, CW, 0.4)
para(tf3, "Zero tolerance for unacceptable behaviour: let one incident slide and you "
          "have just set the bar for the whole team.",
     size=12.5, color=TEAL, italic=True, first=True, space_after=0)
notes(s, "2 min | If your team says any of those three sentences about you, fix that "
         "before anything else. Everything else in management gets easier once "
         "accountability, trust and clarity are in place.")

# --- exercise 1
s, y = exercise(s, "Name the thing", "", "4")
tf = tb(s, ML, y + 0.45, CW, 3.6)
para(tf, "In pairs. 3 minutes, one of you talks, the other listens.", size=15,
     color=MUTED, first=True, space_after=18)
bullets(s, y + 1.0, [
    "Name one behaviour your team tolerates that you don't actually endorse.",
    "Then say, out loud, what it would cost you to name it this week.",
], size=16)
rect(s, ML - 0.15, 4.75, CW + 0.3, 1.0, fill=CARD)
tf2 = tb(s, ML, 4.9, CW, 0.8)
para(tf2, "Debrief: the cost is almost always one 20-minute conversation you have "
          "been avoiding — and the cost of avoiding it compounds monthly.",
     size=13.5, color=TEAL, bold=True, first=True, space_after=0)
notes(s, "4 min | Keep time. The value is in saying the first sentence out loud to "
         "another human — that is the same muscle as the real conversation. Take "
         "2-3 answers in the debrief, no more.")

# --- management trap
s, y = content_slide("Part I · Foundations", "The management trap: drifting from the work",
                     title_size=31)
tf = tb(s, ML, y - 0.06, CW, 0.9)
para(tf, "You shouldn't be writing production code on the critical path — that's "
         "correct, not a failure. But drift too far and you lose the intuitions that "
         "make you useful: what's easy versus hard, what's a real estimate, when "
         "someone is sandbagging, when an estimate is fantasy.",
     size=15, color=INK, first=True, space_after=0, spacing=1.3)
cards(s, y + 1.15, [
    ("Take small, non-critical projects", "A library upgrade. The flaky test you've "
     "been meaning to fix. Nothing on the critical path, nothing that blocks anyone."),
    ("Participate in code review", "Not as the deepest reviewer — enough to track "
     "where the architecture is going and how the team thinks."),
    ("Be the eagle eye", "Sit in design reviews. Listen more than you talk. Ask the "
     "dumb question that unlocks the room."),
], cols=3, height=1.9, head_size=14, body_size=12.5)
tf2 = tb(s, ML, 6.35, CW, 0.5)
para(tf2, "With today's AI tooling, staying close to the trenches is cheaper than it "
          "has ever been. There are no excuses any more.",
     size=12.5, color=TEAL, italic=True, first=True, space_after=0)
notes(s, "1.5 min | The goal is not to stay as technical as a senior engineer. It is "
         "to stay technical enough to tell when the team is stuck on something that "
         "isn't actually the hard problem.")

# ============================================================ PART II =======
divider("II", "Your first 90 days",
        "The one window in your career where \"I don't know yet\" is an acceptable "
        "answer. Use it.")
notes(s, "Transition | This is the most-bookmarked chapter of the handbook. If the "
         "room is new EMs, this is where most of the value is.")

statement("Your job in the first 90 days is not to execute. It is to earn the right to execute.",
          "Credibility is never given — it is always gained. Your title gets you the "
          "meeting; the next 90 days decide everything after it.",
          "The most common new-manager mistake is running fast in week two. That is "
          "not a positive signal — it usually means you're avoiding the slower, "
          "less visible work of finding out what's actually going on.", size=36)
notes(s, "1.5 min | The damage a new EM can do in the first quarter is quiet damage: "
         "reorganising before you understand the team, picking sides in a conflict "
         "whose history you don't know, committing to dates you can't hit.")

# --- three arrivals
s, y = content_slide("Part II · First 90 days", "Three ways you arrive — three different risks",
                     title_size=31)
cards(s, y - 0.02, [
    ("You inherited a team",
     "Risk: putting your stamp on something that already works. You'll know you've "
     "earned the right to change things when your team proposes the same changes "
     "to you first."),
    ("You built the team",
     "Risk: you're too close to everyone, you over-value loyalty and shared history, "
     "and you defer the hard conversations because the team is small and intimate. "
     "Have them sooner than feels comfortable."),
    ("You're the company's first EM",
     "Risk: three founders, three different rubrics for what \"good\" looks like. "
     "Align with them explicitly in your first two weeks — otherwise you'll fail "
     "against all three."),
], cols=3, height=3.1, head_size=15, body_size=13)
tf = tb(s, ML, 6.3, CW, 0.5)
para(tf, "Same calendar, different playbook. Most of the advice that fails assumes "
         "you are in one case and behaving like another.",
     size=12.5, color=TEAL, italic=True, first=True, space_after=0)
notes(s, "2 min | Ask the room which one they are — it changes the entire plan. The "
         "first-EM case is the one people under-price: managing sideways and upward "
         "matters more than downward in that seat.")

# --- 30/60/90 table
s, y = content_slide("Part II · First 90 days", "The 30/60/90 shape", title_size=32)
tf = tb(s, ML, y - 0.08, CW, 0.4)
para(tf, "A rough frame, not a contract. Adjust it to the reality you find on day one.",
     size=14, color=MUTED, first=True, space_after=0)
rows = [
    ["Window", "Mode", "The deliverables"],
    ["Days 1–30", "Listen, map, do not rearrange",
     "A map of the team; a map of the work; a strength-and-gap read on every report; "
     "a stated 1:1 cadence; one credibility moment"],
    ["Days 31–60", "Earn the right to act",
     "One tactical fix the team already wanted; a formal operating cadence; your "
     "first strength map (private); the first growth conversations"],
    ["Days 61–90", "Commit and install the first system",
     "A committed operating model; one non-trivial outcome; the first hard people "
     "call you owe; the 90-day memo"],
]
table(s, y + 0.42, rows, col_w=[1.5, 3.0, CW - 4.5], row_h=1.15, head_h=0.45, size=13)
notes(s, "2 min | Read the three modes as verbs: listen, earn, commit. The most "
         "common failure is spending the whole quarter in mode one, or skipping it "
         "entirely. Both are covered in the mistakes slide.")

# --- days 1-30
s, y = content_slide("Part II · First 90 days", "Days 1–30: listen, and do not rearrange",
                     title_size=30)
bullets(s, y - 0.05, [
    ("Every report, an intro 1:1 in the first five days",
     "Same script for everyone: How did you end up here? What's going well? What's "
     "broken? If you were me, what would you change in month one — and what should I "
     "not touch?"),
    ("Adjacent managers and cross-functional peers",
     "Product, design, the other EMs, your manager. What does my team do well? Where "
     "do we let you down? Some of it is wrong; all of it is signal."),
    ("Skip-levels, above and below",
     "A 360° picture, not the org-chart view from your own seat."),
    ("Ride along with the work",
     "Standups, code review, design reviews, incident calls. Don't participate — "
     "observe. Count who talks, who doesn't, who gets interrupted, who interrupts."),
    ("Read: two quarters of design docs, postmortems, retros, the last review cycle",
     "You are looking for themes, not items."),
], size=14.5, gap=10)
tf = tb(s, ML, 6.45, CW, 0.5)
para(tf, "Month one output: a written one-pager for your manager. What you heard, "
         "what the team is good and bad at, your top three problems — and what you "
         "are not doing yet, and why.",
     size=12.5, color=TEAL, bold=True, first=True, space_after=0)
notes(s, "3 min | The single highest-value slide of this section. Emphasise: write "
         "the answers down in the same format for everyone — patterns emerge fast "
         "when the data is consistent. And the one-pager goes to your manager, not "
         "the team, in month one.")

# --- days 31-60
s, y = content_slide("Part II · First 90 days", "Days 31–60: earn the right to act",
                     title_size=31)
bullets(s, y - 0.05, [
    ("Fix one tactical problem the team already complained about — publicly",
     "The flaky test. Ambiguous incident ownership. The meeting everyone agrees is "
     "useless. Not a strategic one. This is your first credibility deposit; most of "
     "what comes later depends on it."),
    ("Formalise your operating cadence",
     "Weekly 1:1s with an agenda and notes. One team ritual — standup or async, pick "
     "one. A monthly team-health pulse. A quarterly retro on you as their manager."),
    ("Write your first strength map — privately",
     "It will be wrong. Validate it in 1:1s and skip-levels over the next month "
     "before you trust it."),
    ("Name the problems you're going to work on",
     "\"Here's what I've heard. Here are three things I think are worth fixing. "
     "Here's what I'm not starting yet, and why.\" Specificity is a gift."),
], size=14.5, gap=10)
tf = tb(s, ML, 6.45, CW, 0.5)
para(tf, "Vague mission statements — \"we're going to raise the bar\" — read as "
         "corporate noise.", size=12.5, color=TEAL, italic=True, first=True,
     space_after=0)
notes(s, "2.5 min | The tactical fix is the highest-leverage thing in the whole "
         "quarter: it is publicly visible, it costs you nothing politically, and it "
         "buys you the right to ask for harder things later.")

# --- days 61-90
s, y = content_slide("Part II · First 90 days", "Days 61–90: commit", title_size=32)
bullets(s, y - 0.05, [
    ("Commit to an operating model",
     "Sprint cadence, definition of done, on-call rotation, release process. If the "
     "inherited ones work, say so explicitly: \"we're keeping this because it works.\""),
    ("Deliver one non-trivial outcome",
     "Not a transformation — a completed loop. \"We closed the on-call runbook gap.\" "
     "\"We shipped the thing that had been stalled for two quarters.\""),
    ("Make the first hard people call you owe",
     "If someone was already underperforming when you arrived, you've had 60 days of "
     "first-hand evidence. Month three is when you commit to investing in them, or "
     "start the path that doesn't."),
    ("Write your 90-day memo",
     "What you learned, what changed, what didn't and why, what you still don't know."),
], size=14.5, gap=12)
rect(s, ML - 0.15, 6.25, CW + 0.3, 0.72, fill=OCHRE_PALE)
tf = tb(s, ML, 6.4, CW, 0.5)
para(tf, "Letting the hard people call slide is the single most common new-manager "
         "mistake. The team already knows.", size=13, color=INK, bold=True,
     first=True, space_after=0)
notes(s, "2.5 min | Make the hard-call bullet land. New managers consistently wait "
         "a quarter too long because they want more evidence and more rapport. The "
         "team has already made their own read.")

# --- six mistakes
s, y = content_slide("Part II · First 90 days", "Six mistakes that are hard to walk back",
                     title_size=31)
items = [
    ("Reorganising in your first month", "You don't know enough. You are probably solving a people problem by making it look like a structure problem."),
    ("Picking sides in a conflict whose history you don't know", "You'll be wrong, or right for the wrong reasons — and either way you'll have taught the team that politics works on you."),
    ("Announcing priorities before you understand the constraints", "Week two: \"we're focusing on reliability this quarter.\" Week four: the CEO has committed three features to a big customer."),
    ("Matching your predecessor's style because it's easier", "Especially the habits that caused the problems you were hired to fix."),
    ("Promising dates", "In month one the correct answer is \"I don't know yet — here's when I'll have an answer.\" It's the last time in your career that answer is free."),
    ("Going silent", "Listen for 30 days, then 60, then 90. If the team sees no concrete motion by day 45, they'll decide you're indecisive."),
]
tf = tb(s, ML, y - 0.05, CW, 5.0)
for i, (t, d) in enumerate(items):
    p = para(tf, f"{i+1}.  {t}", size=14.5, color=TEAL, bold=True,
             first=(i == 0), space_after=1, spacing=1.15)
    para(tf, "      " + d, size=12.5, color=MUTED, space_after=11, spacing=1.2)
notes(s, "2.5 min | Mistakes 1, 5 and 6 are the ones I would bet on. Ask: which of "
         "these would your last manager have written about you? No answer needed out "
         "loud.")

# --- habits
s, y = content_slide("Part II · First 90 days", "Habits to lock in while you still have permission",
                     title_size=30)
cards(s, y - 0.02, [
    ("Weekly 1:1s, owned by the report",
     "They set the agenda. You bring topics only when nothing else fills the time. "
     "Never cancel — move, don't drop."),
    ("Office hours, or one open channel",
     "One predictable surface where anyone on the team — including skip-levels — can "
     "reach you without scheduling."),
    ("A decision log and a monthly personal retro",
     "A running doc of the non-trivial decisions you made, and why — plus thirty "
     "minutes a month on what worked, what didn't, and what you'll change."),
    ("A \"what I don't know\" list",
     "Start it on day one. Add every question you can't answer; close items as you "
     "can. It's your roadmap for earning expertise."),
], cols=2, height=1.62, head_size=14.5, body_size=12.5)
rect(s, ML - 0.15, 5.62, CW + 0.3, 1.0, fill=OCHRE_PALE)
tf = tb(s, ML, 5.78, CW, 0.8)
para(tf, "If you do one thing: write a private weekly note — what you observed, what "
         "surprised you, what you're unsure about. Reread it every four weeks. The "
         "patterns in your own notes are the closest thing to a truth serum this job "
         "offers.", size=13, color=INK, bold=True, first=True, space_after=0,
     spacing=1.25)
notes(s, "1.5 min | These cost almost nothing to start and are very hard to start "
         "later. The private weekly note is the one I'd keep if I could keep only "
         "one.")

# --- exercise 2
s, y = exercise(s, "Your first 30 days, on one page", "", "5")
tf = tb(s, ML, y + 0.45, CW, 0.5)
para(tf, "Five minutes alone, then compare with the person next to you.", size=15,
     color=MUTED, first=True, space_after=0)
bullets(s, y + 1.05, [
    "The two things you'd map first — the team and the work.",
    "The one tactical fix that would buy you credibility in month two.",
    "The change you are deliberately not making yet — and the sentence you'd say to explain why.",
], size=16)
rect(s, ML - 0.15, 5.6, CW + 0.3, 0.95, fill=CARD)
tf2 = tb(s, ML, 5.75, CW, 0.8)
para(tf2, "This is the month-one one-pager, in draft. If you can't fill in the third "
          "line, you probably haven't decided what you're protecting yet.",
     size=13, color=TEAL, bold=True, first=True, space_after=0, spacing=1.25)
notes(s, "5 min | Circulate. Line three is the diagnostic one — restraint is the "
         "harder discipline. If someone can't articulate what they're not doing, "
         "that's the conversation to have with them privately.")

# ============================================================ PART III ======
divider("III", "The weekly mechanics",
        "The unglamorous 30 minutes a week that decide whether the other four "
        "days work.")
notes(s, "Transition | Part III is the operating rhythm: what you look at, how you "
         "stay honest about it, and the conversations you owe people.")

# --- strength map
s, y = content_slide("Part III · People", "Start with a strength map", title_size=32)
tf = tb(s, ML, y - 0.06, CW, 0.4)
para(tf, "Before you can assign work, plan a project or run a review, you need a map "
         "of what you actually have.", size=15, color=MUTED, first=True, space_after=0)
cards(s, y + 0.5, [
    ("Specific strengths", "\"Deep expertise in X. Best systems thinker on the team.\" "
                           "Not \"good engineer\"."),
    ("Their level, and where they sit", "So your expectations are calibrated to the "
                                        "ladder, not to your mood."),
    ("Weaknesses — the specific ones", "Not the polite ones. This is a private "
                                       "document, and it's only useful if it's true."),
    ("How much you can lean on them, and for what", "This is the column you'll use "
                                                    "every single week."),
], cols=4, height=2.35, head_size=14, body_size=12.5)
rect(s, ML - 0.15, 6.15, CW + 0.3, 0.8, fill=OCHRE_PALE)
tf2 = tb(s, ML, 6.3, CW, 0.6)
para(tf2, "It is your opinion — start there, then validate it in 1:1s and "
          "skip-levels. What you \"know\" about someone in month three will look "
          "embarrassingly wrong by month nine.", size=13, color=INK, bold=True,
     first=True, space_after=0, spacing=1.2)
notes(s, "2 min | This is the input to every assignment, review and growth "
         "conversation you will have. If you only build one document this quarter, "
         "build this one — and keep it private.")

# --- go-to-person trap
s, y = content_slide("Part III · People", "The go-to-person trap", title_size=32)
tf = tb(s, ML, y - 0.06, CW, 0.75)
para(tf, "The default failure mode: your most senior, most reliable engineer gets all "
         "the hard work because they're a safe bet. Six months later they're burned "
         "out and everyone else is stagnant.", size=15, color=INK, first=True,
     space_after=0, spacing=1.3)
bullets(s, y + 0.95, [
    "Assign for strengths and interests, not just proven capability.",
    "Rebalance continually — team capacity is a moving target, not a plan you write once.",
    "Don't move someone off work they own just because somebody else has bandwidth — context-switching has a real cost.",
    "Distribute the de-energising work — on-call, tech debt, docs, interrupts — fairly. The squeaky wheel gets the grease by default, and it's your job to grease the quiet ones too.",
], size=14.5, gap=11)
notes(s, "2 min | Ask who in their team is quietly carrying the worst of it. Most "
         "managers can answer immediately — and are already uncomfortable about the "
         "answer.")

# --- signals
s, y = content_slide("Part III · People", "Signals, not metrics", title_size=32)
tf = tb(s, ML, y - 0.06, CW, 0.5)
para(tf, "You get a read from: weekly 1:1s, scanning PRs and reviews, commit activity "
         "as a trailing indicator, and ticket flow — completion rate, creation rate, "
         "staleness.", size=15, color=INK, first=True, space_after=0, spacing=1.3)
rect(s, ML - 0.15, y + 0.9, CW + 0.3, 1.85, fill=CARD)
line(s, ML - 0.15, y + 0.9, 0.09, color=RED, h=1.85)
tf2 = tb(s, ML + 0.3, y + 1.1, CW - 0.6, 1.5)
para(tf2, "These are not metrics to track. They are logs that help you debug.",
     size=15, color=RED, bold=True, first=True, space_after=8, spacing=1.2)
para(tf2, "Goodhart's Law: \"When a measure becomes a target, it ceases to be a good "
          "measure.\" The moment you reward tickets-per-sprint or commits-per-week, "
          "you have taught the team to game you — and the fastest route to the number "
          "is almost never the thing you actually wanted.",
     size=13, color=INK, space_after=0, spacing=1.3)
tf3 = tb(s, ML, y + 3.0, CW, 0.5)
para(tf3, "Use the signal to debug a person or a system. Never to score one.",
     size=13, color=TEAL, italic=True, first=True, space_after=0)
notes(s, "2 min | This is the slide that prevents your team from gaming you. If you "
         "have ever had a manager who counted PRs, you already know why this matters.")

# --- hard conversations
s, y = content_slide("Part III · People", "The hard conversation you're avoiding",
                     title_size=31)
bullets(s, y - 0.05, [
    ("\"Your code isn't good enough yet.\"",
     "Specifics, not vibes: \"On the last three PRs I saw X, Y, Z — here's what I "
     "expect at your level.\" Vague feedback is worse than no feedback."),
    ("\"You're undermining a teammate.\"",
     "Behaviour, not character: \"In Wednesday's review you cut Alex off twice and "
     "dismissed their approach before they'd explained it — that needs to stop.\" "
     "Don't diagnose motive."),
    ("\"You were expecting a promotion. You're not getting it.\"",
     "Be specific about what's missing and what the path is. Half the damage comes "
     "from the engineer thinking they were close when they weren't."),
    ("\"A senior engineer is blocking junior voices.\"",
     "Make it about their growth as a leader, not their correctness as an engineer — "
     "they're usually right on the technical merits, and that's what makes it "
     "corrosive."),
], size=14, gap=9)
rect(s, ML - 0.15, 6.05, CW + 0.3, 0.85, fill=CARD)
tf2 = tb(s, ML, 6.18, CW, 0.7)
para(tf2, "Prepare the opening sentence and say it out loud first. Leave time for "
          "silence — they may need ten seconds. Follow up in writing, so they can "
          "process it at their own pace.", size=12.5, color=TEAL, bold=True,
     first=True, space_after=0, spacing=1.2)
notes(s, "3 min | The mistake is almost never having the conversation. It is waiting "
         "three months longer than you should have. The opening sentence is the whole "
         "skill — write it, say it out loud, then walk in and say it.")

# --- tech lead partnership
s, y = content_slide("Part III · People", "The tech lead partnership", title_size=32)
rows = [
    ["Who", "Owns"],
    ["Your tech lead", "How things are built — technical soundness and technical execution"],
    ["You", "Who builds them, and how that person grows"],
    ["You both", "When things ship"],
]
table(s, y - 0.05, rows, col_w=[2.2, CW - 2.2], row_h=0.74, head_h=0.5, size=14)
tf = tb(s, ML, y + 2.9, CW, 1.4)
para(tf, "Make this explicit, out loud. The relationship breaks in two predictable "
         "ways when you don't:", size=14.5, color=INK, first=True, space_after=10)
para(tf, "—  You drift into second-guessing technical decisions that aren't yours.",
     size=13.5, color=MUTED, space_after=6)
para(tf, "—  The tech lead drifts into handling people issues that belong on your desk.",
     size=13.5, color=MUTED, space_after=10)
para(tf, "This is one of the highest-leverage relationships on the team. Clear "
         "boundaries, shared accountability, and a daily or weekly sync is what makes "
         "it work — without those, it's a slow-motion failure that eventually costs "
         "you the tech lead.", size=13, color=TEAL, italic=True, space_after=0,
     spacing=1.25)
notes(s, "2 min | The cleanest division of labour in the book. Say it explicitly — "
         "most manager/tech-lead pairs never do, and then spend a year negotiating it "
         "incident by incident.")

# --- burnout
s, y = content_slide("Part III · People", "Burnout — theirs and yours", title_size=32)
tf = tb(s, ML, y - 0.06, CW, 0.4)
para(tf, "THE WARNING SIGNS YOU'LL SEE BEFORE ANY SURVEY DOES", size=11, color=TEAL,
     bold=True, first=True, space_after=0, track=1.2)
bullets(s, y + 0.45, [
    "A high performer who has gone quiet — fewer review comments, shorter 1:1s, no more proactive ideas.",
    "The engineer who used to push back, and has stopped.",
    "Consecutive late nights or weekends that nobody has acknowledged.",
    "Declining quality from someone historically reliable. That's rarely a skill problem — it's a capacity problem.",
], size=13.5, gap=8, width=CW * 0.52)
tf2 = tb(s, ML + CW * 0.56, y - 0.06, CW * 0.44, 0.4)
para(tf2, "WHAT TO ACTUALLY DO", size=11, color=OCHRE, bold=True, first=True,
     space_after=0, track=1.2)
bullets(s, y + 0.45, [
    "Name it privately. \"I've noticed X. Are you okay?\" Don't accept \"I'm fine\" the first time.",
    "Move work off their plate this sprint — actually move it, don't talk about it.",
    "Require the time off. Suggesting vacation is worse than useless.",
    "Fix the structural cause. If one person is burning out, the team usually is too.",
], size=13.5, gap=8, left=ML + CW * 0.56, width=CW * 0.44 - 0.1, bullet_color=OCHRE)
rect(s, ML - 0.15, 6.05, CW + 0.3, 0.85, fill=OCHRE_PALE)
tf3 = tb(s, ML, 6.18, CW, 0.7)
para(tf3, "And protect yourself: you are the last line of defence. The pressure "
          "doesn't disappear when you shield your team — it lands on you. Notice when "
          "you've stopped being curious: that's the earliest sign.", size=12.5,
     color=INK, bold=True, first=True, space_after=0, spacing=1.2)
notes(s, "2.5 min | The two-column contrast is the point: recognition without "
         "structural action is theatre. Managers usually notice the signs correctly "
         "and then do nothing that changes the load.")

# --- exercise 3
s, y = exercise(s, "Write the opening sentence", "", "4")
tf = tb(s, ML, y + 0.45, CW, 0.5)
para(tf, "Four minutes. Write it, then read it to the person next to you.", size=15,
     color=MUTED, first=True, space_after=0)
bullets(s, y + 1.05, [
    "Pick the conversation you have been avoiding. Write the exact first two sentences you would say.",
    "Read them aloud to your partner.",
    "Your partner answers one question: would you hear that as a fact, or as an attack?",
], size=16)
rect(s, ML - 0.15, 5.6, CW + 0.3, 0.95, fill=CARD)
tf2 = tb(s, ML, 5.75, CW, 0.8)
para(tf2, "The first twenty seconds are where the most damage happens — and the only "
          "part you can rehearse.", size=13, color=TEAL, bold=True, first=True,
     space_after=0, spacing=1.25)
notes(s, "4 min | This is the exercise people remember. The read-aloud is the whole "
         "value: written feedback that reads fine often sounds like an attack when "
         "spoken. Take two examples if anyone volunteers.")

# ============================================================ PART IV =======
divider("IV", "Leverage: delegation and communication",
        "Past a certain point, everything you get done goes through somebody else.")
notes(s, "Transition | Part IV is the scale section. If Part III was about doing the "
         "job well, this is about doing it at a size you can't personally touch.")

# --- delegate ownership
s, y = content_slide("Part IV · Delivery", "Delegate ownership, not tasks", title_size=32)
rect(s, ML, y - 0.02, CW * 0.47, 2.6, fill=CARD)
line(s, ML, y - 0.02, 0.09, color=RED, h=2.6)
tf = tb(s, ML + 0.32, y + 0.25, CW * 0.47 - 0.6, 0.3)
para(tf, "A TASK", size=11, color=RED, bold=True, first=True, space_after=0, track=1.2)
tf1 = tb(s, ML + 0.32, y + 0.65, CW * 0.47 - 0.6, 1.7)
para(tf1, "\"Jordan, can you update the database schema for analytics?\"",
     size=14.5, color=INK, first=True, space_after=12, spacing=1.3)
para(tf1, "You delegated the typing and kept all of the thinking. Jordan executes "
          "your design and learns nothing, and you are still the bottleneck next "
          "quarter.", size=12.5, color=MUTED, space_after=0, spacing=1.25)
rect(s, ML + CW * 0.53, y - 0.02, CW * 0.47, 2.6, fill=OCHRE_PALE)
line(s, ML + CW * 0.53, y - 0.02, 0.09, color=TEAL, h=2.6)
tf2 = tb(s, ML + CW * 0.53 + 0.32, y + 0.25, CW * 0.47 - 0.6, 0.3)
para(tf2, "OWNERSHIP", size=11, color=TEAL, bold=True, first=True, space_after=0,
     track=1.2)
tf3 = tb(s, ML + CW * 0.53 + 0.32, y + 0.65, CW * 0.47 - 0.6, 1.7)
para(tf3, "\"Jordan, we need to store analytics data for the new dashboard. "
          "Requirements: 1M records, queries under 100ms. You own the solution — "
          "schema, migration, deployment. Sync Monday for your proposal.\"",
     size=14.5, color=INK, first=True, space_after=12, spacing=1.3)
para(tf3, "Ownership creates motivation. You review the approach instead of "
          "micromanaging the steps.", size=12.5, color=TEAL, space_after=0, spacing=1.25)
tf4 = tb(s, ML, 5.35, CW, 1.4)
para(tf4, "The mental model for the engineers in the room: your job is to identify "
          "each engineer's potential energy — the direction they naturally want to "
          "fall — and then shape the valley so that the path of least resistance "
          "leads where the team needs to go. You don't push them down the slope. You "
          "arrange the landscape.", size=13.5, color=TEAL, italic=True, first=True,
     space_after=0, spacing=1.3)
notes(s, "3 min | The two quotes are the crash course. The difference is where the "
         "thinking happened. Ask the room: how much of what you delegated last month "
         "was the left column?")

# --- delegation levels
s, y = content_slide("Part IV · Delivery", "Five levels of delegation — and when to use each",
                     title_size=29)
rows = [
    ["Level", "What it sounds like", "Use when"],
    ["1 · Tell", "\"Production is down. Run these exact commands.\"", "High stakes, inexperienced person, urgent"],
    ["2 · Sell", "\"I think Postgres, because we need strong consistency. Here's my reasoning — thoughts?\"", "You have a strong opinion but want buy-in"],
    ["3 · Consult", "\"We need a deployment strategy. I've outlined three options — what do you think?\"", "You want input before deciding"],
    ["4 · Agree", "\"Let's decide together as a team.\"", "The team owns the call"],
    ["5 · Delegate", "\"You own the charting-library decision. Keep me posted.\"", "Capable person, manageable stakes"],
]
table(s, y - 0.05, rows, col_w=[1.7, CW * 0.5, CW - 1.7 - CW * 0.5], row_h=0.68,
      head_h=0.45, size=12.5)
tf = tb(s, ML, 6.05, CW, 0.8)
para(tf, "Two predictable failures. Drifting to Level 1 on decisions that should be "
         "Level 5 — micromanaging capable engineers on things that don't matter much. "
         "And drifting to Level 5 on decisions that should be Level 1 — abdicating on "
         "someone who isn't ready.", size=13, color=TEAL, italic=True, first=True,
     space_after=0, spacing=1.25)
notes(s, "2.5 min | Naming the level out loud before you delegate is a cheap, "
         "surprisingly effective habit — it stops the drift in both directions, and "
         "it tells the engineer how much latitude they actually have.")

# --- never delegate
s, y = content_slide("Part IV · Delivery", "What you cannot delegate", title_size=32)
bullets(s, y - 0.05, [
    "Letting people go — especially if you hired them.",
    "Non-reversible decisions with a major blast radius.",
    "Politically sensitive communications.",
    "Final accountability. You can delegate work; you cannot delegate your name being on the outcome.",
], size=16, gap=16)
rect(s, ML - 0.15, 5.15, CW + 0.3, 1.5, fill=CARD)
tf = tb(s, ML + 0.2, 5.38, CW - 0.4, 1.1)
para(tf, "\"It is not my job to make the decision. It is my job to make sure the best "
         "decision gets made.\"", size=17, color=TEAL, bold=True, italic=True,
     first=True, space_after=8, spacing=1.2)
para(tf, "The instinct of a strong IC turned manager is to be the decision-maker, "
         "because that's how you added value before. It isn't any more. Your leverage "
         "is making sure the decision happens, by the right people, with the right "
         "context, on the right timescale.", size=12.5, color=INK, space_after=0,
     spacing=1.25)
notes(s, "2 min | The quote is the reframe of the whole section. Seniority stops "
         "being 'I decide' and starts being 'I make sure it gets decided well'.")

# --- three directions
s, y = content_slide("Part IV · Delivery", "Communicating in three directions", title_size=31)
cards(s, y - 0.02, [
    ("Down — to your team",
     "Transparency is the baseline, not the aspiration. Explain the why behind "
     "decisions. The test: six months later your team should be able to point at "
     "your update and say \"that's when we knew what was happening.\""),
    ("Up — to leadership",
     "Never surprise your manager. Report in their language, not yours: \"on track, "
     "one risk, here's the mitigation.\" And offer decisions, not just status — "
     "\"I recommend B unless you object\" beats \"we're blocked.\""),
    ("Sideways — to peers",
     "Invest before you need something — the deposit is what lets you make a "
     "withdrawal later. Make trade-offs explicit: \"if we take this on, the dashboard "
     "slips three weeks.\" And credit generously; it's pure ROI."),
], cols=3, height=3.15, head_size=15, body_size=13)
rect(s, ML - 0.15, 6.05, CW + 0.3, 0.85, fill=OCHRE_PALE)
tf = tb(s, ML, 6.18, CW, 0.7)
para(tf, "Bad news goes upward early, factually, with a plan, and in writing. Never "
          "let your manager hear it from someone else first — the damage from that is "
          "always larger than the news.", size=12.5, color=INK, bold=True, first=True,
     space_after=0, spacing=1.2)
notes(s, "2.5 min | Three directions, one rule: no surprises. The sideways column is "
         "the one people skip, and it's the one that determines whether anything "
         "cross-team actually ships.")

# --- managing up
s, y = content_slide("Part IV · Delivery", "Managing up: three rules", title_size=32)
cards(s, y - 0.02, [
    ("Know what they actually care about",
     "Not in the abstract. What metric are they measured on? What does their boss "
     "ask them about? Your credibility with them comes from being useful against "
     "their goals, not from demonstrating your cleverness."),
    ("Ask for the cadence they want",
     "Some want a structured weekly update. Some want ad-hoc pings. Some want nothing "
     "until something is on fire. Ask — don't guess."),
    ("Be predictable",
     "Ship what you said you'd ship. Flag risks before they become problems. "
     "Predictability is the foundation of autonomy: managers give latitude to the "
     "reports they don't have to worry about."),
], cols=3, height=2.7, head_size=15, body_size=13)
tf = tb(s, ML, 5.9, CW, 1.0)
para(tf, "And push back deliberately: pick your battles, frame it as a shared problem "
         "(\"I want us to hit the Q2 goal, and I'm worried this won't get us there — "
         "here's what I'd propose instead\"), then commit once the decision is made. "
         "Private dissent, public commitment.", size=13.5, color=TEAL, italic=True,
     first=True, space_after=0, spacing=1.3)
notes(s, "2 min | Most new EMs over-invest downward and neglect the relationship with "
         "their own manager, then are surprised when things go sideways. The "
         "public-commitment rule is what makes you safe to disagree with.")

# ============================================================ PART V ========
divider("V", "Managing in the AI era",
        "What actually changed, what didn't, and the three things your org needs by "
        "name.")
notes(s, "Transition | The last section. Written for where the industry actually is, "
         "not where it was in 2022 — and deliberately short on hype.")

# --- three changes
s, y = content_slide("Part V · The AI era", "Three things materially changed", title_size=32)
cards(s, y - 0.02, [
    ("The unit of output got smaller and more frequent",
     "An engineer who shipped 3–5 PRs a week now ships 15–25, and a significant "
     "fraction of those are agent-generated and human-reviewed. The firehose is real."),
    ("The expertise moved from writing to specifying and reviewing",
     "Less authoring, more directing — or there should be, if they're doing it right. "
     "\"Defining what should be built, reviewing what was built, owning whether it "
     "works\" is the growing skill."),
    ("The junior-to-senior apprenticeship broke down",
     "Juniors used to build judgment by writing a lot of bad code and being told why "
     "it was bad. Agents compressed that phase to almost nothing — a productivity win "
     "and a learning crisis at the same time."),
], cols=3, height=3.0, head_size=15, body_size=13)
tf = tb(s, ML, 6.25, CW, 0.6)
para(tf, "Everything else in this section is a consequence of one of those three. "
         "If you read a management book published before 2024 that doesn't mention "
         "coding agents, treat its delivery advice with caution.",
     size=12.5, color=TEAL, italic=True, first=True, space_after=0, spacing=1.25)
notes(s, "2 min | The honest version of the productivity claim: roughly 1.3–1.8x for "
         "well-scoped feature work, essentially unchanged for architecture, "
         "migrations, incident response and product strategy. The third one — the "
         "apprenticeship — is the unsolved problem of our era.")

# --- PR firehose
s, y = content_slide("Part V · The AI era", "The PR firehose is no longer signal",
                     title_size=31)
tf = tb(s, ML, y - 0.06, CW, 0.8)
para(tf, "An engineer with an agent can generate volume without doing any of the "
         "harder work: the design, the trade-offs, the cleanup of the thing the agent "
         "got 80% right and failed on the last 20%.", size=15, color=INK, first=True,
     space_after=0, spacing=1.3)
tf2 = tb(s, ML, y + 1.0, CW, 0.4)
para(tf2, "WHAT TO LOOK AT INSTEAD", size=11, color=OCHRE, bold=True, first=True,
     space_after=0, track=1.2)
bullets(s, y + 1.45, [
    "The quality of their code review comments — the highest-signal activity on a 2026 team.",
    "Design docs and written reasoning. That is the work that can't be delegated, and the work that compounds.",
    "Their performance during an incident. It tells you more than a month of commits.",
    "What the junior engineers ask them. If nobody asks, they're isolated or they're not senior.",
    "Outcomes that actually moved: the metric, the adoption, the reliability.",
], size=14, gap=6)
rect(s, ML - 0.15, 6.2, CW + 0.3, 0.72, fill=OCHRE_PALE)
tf3 = tb(s, ML, 6.32, CW, 0.6)
para(tf3, "Credit the engineer for the outcome, not the keystrokes they personally "
          "typed — but the engineer who ships 50 PRs and cannot explain any of them "
          "is not a strong engineer. They're a rubber-stamping pipeline.",
     size=12.5, color=INK, bold=True, first=True, space_after=0, spacing=1.2)
notes(s, "2 min | If you take one evaluation idea from today: review comment quality "
         "and design docs. Both are cheap for you to sample and nearly impossible to "
         "fake at volume.")

# --- three scaffolds
s, y = content_slide("Part V · The AI era", "Three things your org needs, by name",
                     title_size=31)
cards(s, y - 0.02, [
    ("An AI czar",
     "One named owner, 20–50% of their time. Not a committee. Three jobs: filter what "
     "actually matters from the weekly breakthrough, own the spend, and lower the "
     "activation energy for experiments. Distributed responsibility produces "
     "distributed inattention."),
    ("A place to learn from each other",
     "Biweekly, 30 minutes, two or three engineers, five minutes each: here's what I "
     "tried, here's what happened, here's what I'd do differently. Failures count as "
     "much as wins — the losses people hide are the ones their teammates repeat."),
    ("A harness that makes failure safe",
     "Hard CI gates — types, lint, security, dependency, secrets — that all block "
     "merge. Real review on every agent-generated PR. Observability that surfaces the "
     "unusual in minutes, not days."),
], cols=3, height=3.3, head_size=15, body_size=13)
rect(s, ML - 0.15, 6.05, CW + 0.3, 0.85, fill=CARD)
tf = tb(s, ML, 6.18, CW, 0.7)
para(tf, "The readiness test — say it out loud and mean it: \"An agent cannot ship "
          "bad code to production in our org without at least one human looking at "
          "it and CI catching the obvious problems.\"", size=13, color=TEAL, bold=True,
     first=True, space_after=0, spacing=1.2)
notes(s, "2.5 min | The most common 2026 mistake is treating AI adoption as a tooling "
         "decision: 'we bought the licences, we're good.' The tool is 10% of it. The "
         "czar, the forum and the harness are the other 90%.")

# --- what didn't change
s, y = content_slide("Part V · The AI era", "What didn't change", title_size=32)
bullets(s, y - 0.05, [
    "1:1s, strength maps, hard conversations, growth planning. None of it has been automated, and none of it should be.",
    "Reviews, OKRs, PIPs, promotions. Budgets and headcount. Org design — Conway's Law didn't get repealed.",
    "Testing, on-call and incident response: unchanged in principle, somewhat changed in tooling.",
], size=16, gap=14)
rect(s, ML - 0.15, 4.9, CW + 0.3, 1.75, fill=CARD)
tf = tb(s, ML + 0.25, 5.15, CW - 0.5, 1.3)
para(tf, "If the core of the job — setting engineers up to have impact, grow, and feel "
         "safe doing it — has gotten less important in the AI era, I haven't seen it. "
         "If anything it's gotten more important: when the mechanical work is "
         "automated, judgment and relationships are what's left. And those are what "
         "managers produce.", size=14, color=TEAL, bold=True, first=True, space_after=0,
     spacing=1.3)
notes(s, "1.5 min | This is the reassurance slide, and it's honest, not comforting. "
         "Engineers are anxious and you owe them a truthful read: the skill at risk is "
         "'writing production code from specs'; the skill gaining value is judgment. "
         "Don't pretend nothing changed, and don't pretend everything did.")

# ============================================================ CLOSE =========
s, y = content_slide("Close", "Five things to take back on Monday", title_size=32)
items = [
    ("Lead people, manage things.", "And check what your calendar says you believe."),
    ("The bar is the worst behaviour you tolerate.", "Not the values doc."),
    ("In the first 90 days, earn the right to execute.", "Listen, one visible bet, then commit."),
    ("Delegate ownership, not tasks.", "Shape the valley; don't push them down it."),
    ("No surprises — upward or downward.", "Early, factual, with a plan."),
]
tf = tb(s, ML, y - 0.02, CW, 4.6)
for i, (t, d) in enumerate(items):
    para(tf, f"{i+1}.   {t}", size=17, color=TEAL, bold=True, first=(i == 0),
         space_after=2, spacing=1.15)
    para(tf, "       " + d, size=13, color=MUTED, space_after=14, spacing=1.2)
tf2 = tb(s, ML, 6.15, CW, 0.8)
para(tf2, "And one habit worth more than the five: a private weekly note, reread every "
          "four weeks. It's the closest thing to a truth serum this job offers.",
     size=13, color=INK, bold=True, italic=True, first=True, space_after=0)
notes(s, "2 min | Read the five out loud and stop. This is the slide people photograph "
         "— keep it clean and don't add to it.")

# --- closing / Q&A
s = slide(CREAM)
s.shapes.add_picture("cover.png", Inches(SW - 4.3), Inches(2.05), Inches(3.4),
                     Inches(3.4))
tf = tb(s, ML, 1.3, 7.0, 0.3)
para(tf, "Thank you", size=11.5, color=TEAL, bold=True, first=True, space_after=0,
     track=1.4, caps=True)
tf2 = tb(s, ML, 1.7, 7.3, 2.4)
para(tf2, "Fork it. Adapt it. Disagree with it.", size=33, color=INK, bold=True,
     first=True, space_after=14, spacing=1.05)
para(tf2, "Management is not about copying someone else's playbook — it's about "
          "building your own and being deliberate about it. Everything in today's "
          "deck is a starting point, not a rule.", size=14, color=MUTED, space_after=0,
     spacing=1.35)
line(s, ML, 4.6, 1.5, color=OCHRE, h=0.06)
tf3 = tb(s, ML, 4.9, 7.3, 1.6)
para(tf3, "Engineering Management: The First Dirty Dozen", size=14, color=INK,
     bold=True, first=True, space_after=6)
para(tf3, "Read it start to finish once; after that it's a reference. The most "
          "bookmarked chapters are Your First 90 Days, Performance & Development, "
          "and Team Structure.", size=12.5, color=MUTED, space_after=10, spacing=1.3)
para(tf3, "github.com/msanvido/eng-managers-handbook   ·   Where do you want to go "
          "next?", size=12.5, color=TEAL, bold=True, space_after=0)
notes(s, "2 min | Hand over to Q&A. Three questions that always land: what's the "
         "hardest conversation you're avoiding; what does your team think you care "
         "about; and what are you not doing yet, and why.")

prs.save("workshop-deck.pptx")
print("slides:", len(prs.slides._sldIdLst))
print("saved workshop-deck.pptx")
