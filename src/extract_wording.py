"""Question wording, British and US versions side by side (handbook Step 1.7 and 1.8).

    uv run python -m src.extract_wording [--limit 5]

For every item in data/items_draft.csv asked in both countries, finds the question in the
national questionnaires (pdftotext), using the variable reports (ZA*_cdb.pdf) only to know
which question to look for: the master question number, stem and item. Writes
data/wording.csv and data/wording.xlsx with the GB and US stem, item and substantive
options, the page in each PDF, an automatic comparison (differs_auto, differs_detail), two
country-reference flags (country_ref: the model wording leaves a country reference for the
model to resolve, such as "this country" or "Parliament"; country_ref_source: a GB or US
questionnaire names the country or has a WVS placeholder), the wording the models will see
(British spelling, no country names, substantive options only), the "Can't choose" gap and
the 10- and 5-point rules.
type, theme, flag and tag_note come from data/tags_draft.csv (Step 1.9) if it exists
(--tags); src.build_review turns the sheet into data/review.xlsx for checking.

Questionnaires (data/raw/):
    issp2016  ZA6900_q_gb.pdf (BSA 2016 self-completion booklet A), ZA6900_q_us-en.pdf
    issp2018  ZA7570_q_gb.pdf (BSA 2018 booklet A), ZA7570_q_us-en.pdf
    issp2021  ZA8783_v1-0-0.data/ZA8783_q_gb.pdf (NatCen panel), ZA8000_q_us-en.pdf
    evs_wvs   ZA7500_q_gb.pdf (EVS 2017 as asked in Britain) and
              F00008646-WVS7_Questionnaire_USA_2017_English.pdf (WVSA's questionnaire for the
              USA), looked for in data/raw/docs/ZA7505/ then data/raw/; the master
              questionnaires otherwise (source_note says so)

Text comes from `pdftotext -bbox`: the words of `pdftotext -layout` with their positions,
which the grids need (column headers stacked over several lines are assigned to the code
column below them). The -layout text of each PDF is written to data/interim/wording_txt/
for reading alongside the sheet.
"""

from __future__ import annotations

import html
import re
import subprocess
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from src.adapters.common import INTERIM, ROOT

RAW = ROOT / "data" / "raw"
TXT_DIR = INTERIM / "wording_txt"


@dataclass
class Word:
    page: int
    x0: float
    y0: float
    x1: float
    y1: float
    text: str

    @property
    def xc(self) -> float:
        return (self.x0 + self.x1) / 2


@dataclass
class Line:
    page: int
    words: list[Word] = field(default_factory=list)

    @property
    def y(self) -> float:
        return min(w.y0 for w in self.words)

    @property
    def y1(self) -> float:
        return max(w.y1 for w in self.words)

    @property
    def x0(self) -> float:
        return self.words[0].x0

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    def __repr__(self) -> str:
        return f"<p{self.page} x{self.x0:.0f} y{self.y:.0f} {self.text[:80]!r}>"


WORD_RE = re.compile(
    r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>'
)


@lru_cache(maxsize=None)
def pdf_lines(path: Path) -> tuple[Line, ...]:
    """Words from `pdftotext -bbox`, grouped into lines by their vertical position.

    Also writes the `pdftotext -layout` text next to it in data/interim/wording_txt/ for
    reading alongside the sheet.
    """
    TXT_DIR.mkdir(parents=True, exist_ok=True)
    layout = TXT_DIR / f"{path.stem}.txt"
    if not layout.exists():
        subprocess.run(["pdftotext", "-layout", str(path), str(layout)], check=True)
    out = subprocess.run(
        ["pdftotext", "-bbox", str(path), "-"], check=True, capture_output=True, text=True
    ).stdout
    lines: list[Line] = []
    for page_no, page in enumerate(out.split("<page ")[1:], start=1):
        words = [
            Word(page_no, float(a), float(b), float(c), float(d), html.unescape(t))
            for a, b, c, d, t in WORD_RE.findall(page)
        ]
        words.sort(key=lambda w: ((w.y0 + w.y1) / 2, w.x0))
        current: list[Word] = []
        for w in words:
            if current and abs((w.y0 + w.y1) / 2 - (current[0].y0 + current[0].y1) / 2) > 2.5:
                lines.append(Line(page_no, sorted(current, key=lambda v: v.x0)))
                current = []
            current.append(w)
        if current:
            lines.append(Line(page_no, sorted(current, key=lambda v: v.x0)))
    return tuple(lines)


# ---------------------------------------------------------------------------------------
# Variable reports: master question number, stem, item and options (for locating only)
# ---------------------------------------------------------------------------------------


@dataclass
class Master:
    var: str
    qno: str  # ISSP "Q2a"; EVS/WVS "Q1B" (EVS5 master)
    stem: str
    item: str
    options: list[str]
    wvs_qno: str = ""  # EVS/WVS only: WVS7 master number


def _layout_text(path: Path) -> str:
    return subprocess.run(
        ["pdftotext", "-layout", str(path), "-"], check=True, capture_output=True, text=True
    ).stdout


PAGE_FURNITURE = re.compile(
    r"^\s*(page \d+|ISSP \d{4} - .*|GESIS Study No\..*|Joint EVS/WVS.*|Version \d.*doi.*)\s*$"
)


def _paragraphs(lines: list[str]) -> list[str]:
    paras, cur = [], []
    for ln in lines:
        if PAGE_FURNITURE.match(ln):
            continue
        if ln.strip():
            cur.append(ln.strip())
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    if cur:
        paras.append(" ".join(cur))
    return paras


CODE_LINE = re.compile(r"^(-?\d+)\s+(.+)$")


@lru_cache(maxsize=None)
def issp_masters(cdb: Path) -> dict[str, Master]:
    """ISSP variable report entries: 'v2 - Q2a Label', then 'Q2' stem, 'Q2a' item, codes."""
    text = _layout_text(cdb).splitlines()
    head = re.compile(r"^(v\d+) - (Q\d+[a-z]?)\b")
    starts = [i for i, ln in enumerate(text) if head.match(ln)]
    out: dict[str, Master] = {}
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(text)
        block = text[i:end]
        stop = next((k for k, ln in enumerate(block) if " by c_alphan" in ln), len(block))
        var, qno = head.match(block[0]).groups()
        paras = _paragraphs(block[1:stop])
        stem = item = ""
        options: list[str] = []
        target = None
        parts: dict[str, list[str]] = {"stem": [], "item": []}
        for p in paras:
            m = re.match(r"^Q\d+([a-z]*)\s+(.*)$", p)
            if m:
                target = "item" if m.group(1) else "stem"
                if parts[target]:  # a second heading of the same kind ends the text
                    target = None
                    continue
                p = m.group(2)
            elif CODE_LINE.match(p) or p.startswith(("Answer categories", "Variable code")):
                target = None
            if target and not (p.startswith("(") and p.endswith(")")):
                parts[target].append(p)
        stem, item = " ".join(parts["stem"]), " ".join(parts["item"])
        codes = [CODE_LINE.match(ln.strip()) for ln in block[1:stop]]
        seen = set()
        for m in codes:
            if m and m.group(1) not in seen and int(m.group(1)) >= 0:
                seen.add(m.group(1))
                options.append(m.group(2).strip())
        out[var] = Master(var, qno, stem, item, options)
    return out


@lru_cache(maxsize=None)
def evs_masters(cdb: Path) -> dict[str, Master]:
    """ZA7505 entries: 'A001 - Label', stem, 'Master Question in EVS5 (Q1B); in WVS7 (Q1):',
    item text, codes."""
    text = _layout_text(cdb).splitlines()
    head = re.compile(r"^([A-H]\d{3}\w*) - (.*)$")
    starts = [i for i, ln in enumerate(text) if head.match(ln)]
    out: dict[str, Master] = {}
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(text)
        block = text[i:end]
        var = head.match(block[0]).group(1)
        mq = next((k for k, ln in enumerate(block) if "Master Question in" in ln), None)
        if mq is None:
            continue
        evs = re.search(r"EVS5 \((Q[^)]+)\)", block[mq])
        wvs = re.search(r"WVS7 \((Q[^)]+)\)", block[mq])
        stem = " ".join(_paragraphs(block[1:mq]))
        rest = _paragraphs(block[mq + 1 :])
        item = rest[0] if rest and not CODE_LINE.match(rest[0]) else ""
        options = []
        for ln in block[mq + 1 :]:
            m = CODE_LINE.match(ln.strip())
            if m and int(m.group(1)) >= 0 and m.group(2) not in options:
                options.append(m.group(2).strip())
            if ln.strip().startswith(("EVS5:", "WVS7:")):
                break
        out[var] = Master(
            var,
            evs.group(1) if evs else "",
            stem,
            item,
            options,
            wvs_qno=wvs.group(1) if wvs else "",
        )
    return out


# ---------------------------------------------------------------------------------------
# Text normalisation: spelling, country names, interviewer cues
# ---------------------------------------------------------------------------------------

US_TO_GB = {
    "favor": "favour", "favors": "favours", "favorable": "favourable", "favored": "favoured",
    "unfavorable": "unfavourable", "favorite": "favourite",
    "labor": "labour", "neighbor": "neighbour", "neighbors": "neighbours",
    "neighborhood": "neighbourhood", "neighborhoods": "neighbourhoods",
    "behavior": "behaviour", "behaviors": "behaviours", "honor": "honour", "color": "colour",
    "humor": "humour", "rumor": "rumour", "harbor": "harbour", "endeavor": "endeavour",
    "center": "centre", "centers": "centres", "defense": "defence", "offense": "offence",
    "license": "licence", "program": "programme", "programs": "programmes",
    "toward": "towards", "afterward": "afterwards", "gotten": "got",
    "judgment": "judgement", "fulfill": "fulfil", "fulfilling": "fulfilling",
    "enroll": "enrol", "skeptical": "sceptical", "gray": "grey", "pediatric": "paediatric",
    "anesthetic": "anaesthetic", "fetus": "foetus", "ageing": "ageing", "aging": "ageing",
    "traveling": "travelling", "traveled": "travelled", "canceled": "cancelled",
    "counseling": "counselling", "jewelry": "jewellery", "mold": "mould",
    "healthcare": "health care", "percent": "per cent", "e-mail": "email", "e-mails": "emails",

}
IZE = re.compile(
    r"\b(organ|real|recogn|critic|legal|author|util|prior|priorit|emphas|minim|maxim|special|apolog|"
    r"civil|modern|central|social|character|categor|summar|subsid|mobil|stabil|equal|"
    r"privat|national|neutral|penal|harmon|global|liberal|standard|computer|hospital|"
    r"victim|stigmat|sympath|jeopard|democrat|individual|internal|marginal|normal|"
    r"capital|commercial|industrial|polar|rational|secular|western|westerni)iz(e|es|ed|ing|ation|ations|er|ers)\b"
)


def british(text: str) -> str:
    """US to British spelling (word list plus -ize/-ization stems), keeping capitals."""

    def word(m: re.Match) -> str:
        w = m.group(0)
        gb = US_TO_GB.get(w.lower())
        if gb is None:
            return w
        return gb.capitalize() if w[0].isupper() else gb

    text = IZE.sub(lambda m: m.group(1) + "is" + m.group(2), text)
    text = re.sub(r"(?i)\b(Organ|Real|Recogn|Critic|Author|Special|Civil|Modern|Social|"
                  r"Privat|National|Western)iz(e|es|ed|ing|ation|ations)\b",
                  lambda m: m.group(1) + "is" + m.group(2), text)
    return re.sub(r"[A-Za-z][A-Za-z-]*", word, text)


# Country names and adjectives, longest first. Replaced by a placeholder for comparison.
COUNTRY_TERMS = [
    r"the United States of America", r"the United States", r"United States", r"the U\.?S\.?A?\.?",
    r"America", r"Americans", r"American", r"U\.\s?S\.?",
    r"Great Britain", r"the United Kingdom", r"United Kingdom", r"the UK", r"Britain",
    r"British", r"Britons", r"Scotland", r"Scottish", r"England", r"English",
    r"\[COUNTRY\]", r"COUNTRY", r"\(Britain/Scotland\)", r"\(British/Scottish\)",
]
COUNTRY_RE = re.compile(
    r"(?<![\w])(" + "|".join(sorted(COUNTRY_TERMS, key=len, reverse=True)) + r")(?![\w])"
)
# the WVS master's placeholders for the country ('[your country]', "[country's nationality]")
PLACEHOLDER_RE = re.compile(r"\[(?:the )?(?:COUNTRY|[Cc]ountry|your country|my country|"
                            r"country['’]s nationality)\]")
NATIONAL_FILL = re.compile(r"\{IF BriScoSA = 1: [“\"]?([^”\";]+?)[”\"]?; IF BriScoSA = 2: [^}]*\}")


def resolve_fills(text: str) -> str:
    """ZA8783 text fills: GB-wide respondents (BriScoSA = 1) saw the first, 'Britain'."""
    return NATIONAL_FILL.sub(lambda m: m.group(1), text)


# Interviewer and self-completion cues: not part of the question's wording. Removed before
# texts are compared and from the model wording, but only where they stand apart from the
# question's sentences: in brackets that open with an instruction word, or in capitals.
# Words inside a sentence stay, even when they are about the mode ("would you say",
# "I read out", "Please tick one box on each line to show how much you agree").
CUE_BRACKETED = re.compile(
    r"\(\s*(?:please|read|code|show card|interviewer|would you say|should it be)\b[^)]*\)\s*:?",
    re.I,
)
# two or more words in capitals: 'READ OUT', 'SHOW CARD', 'PLEASE TICK ONE BOX ON EACH LINE'
CUE_CAPITALS = re.compile(r"(?<![\w\[])(?:[A-Z][A-Z'’]+[ \t]+)+[A-Z][A-Z'’]+(?![\w\]])")
CUE_OTHER = re.compile(r"\bG_ReadOut_\w+|\(\s*\)")


def _square(m: re.Match) -> str:
    """'[HAND CARD C4]' is an instruction and goes; '[Europe]', '[county,]' and '[churches]'
    are fills, kept without the brackets; '[COUNTRY]' stays as the placeholder it is."""
    inner = m.group(1).strip()
    if inner == "COUNTRY":
        return m.group(0)
    if inner.upper() == inner and re.search(r"[A-Z]", inner):
        return " "
    return inner.rstrip(" ,;")


def strip_cues(text: str) -> str:
    text = re.sub(r"\[([^\]]*)\]", _square, text)
    text = CUE_BRACKETED.sub(" ", text)
    if re.search(r"[a-z]", text):  # a label all in capitals is a label ('NO MOTHER/...')
        text = CUE_CAPITALS.sub(" ", text)
    text = CUE_OTHER.sub(" ", text)
    text = re.sub(r"(\.\.\.|…)(\s*(\.\.\.|…))+", "…", text)  # 'you are…READ OUT…'
    return re.sub(r"\s+", " ", text).strip()


def norm_words(text: str, placeholder: str = "xcountry") -> list[str]:
    """Lower-case words for comparison: cues removed, British spelling, country names
    replaced by a placeholder, punctuation dropped."""
    text = PLACEHOLDER_RE.sub(f" {placeholder} ", text)
    text = strip_cues(resolve_fills(text))
    text = COUNTRY_RE.sub(f" {placeholder} ", text)
    text = british(text)
    text = text.lower().replace("’", "'").replace("‘", "'").replace("´", "'")
    text = re.sub(r"\bthis country\b", placeholder, text)
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text)


def similarity(a: str, b: str) -> float:
    """Token-set overlap (Dice) of two texts after normalisation."""
    wa, wb = set(norm_words(a)), set(norm_words(b))
    if not wa or not wb:
        return 0.0
    return 2 * len(wa & wb) / (len(wa) + len(wb))


# ---------------------------------------------------------------------------------------
# National questionnaires
# ---------------------------------------------------------------------------------------


@dataclass
class Record:
    """One question or sub-item as printed in a national questionnaire."""

    qno: str  # as printed: 'Q2', 'Q2a', 'PROTEST1', 'v149'
    stem: str
    item: str
    options: list[str]
    page: int
    note: str = ""
    row: int = 0  # position among the question's sub-items (1-based), 0 for a lone question

    @property
    def full(self) -> str:
        return f"{self.stem} {self.item}".strip()


NONSUBSTANTIVE = re.compile(
    r"^(can['’´]?t choose|don['’´]?t know|dk|na|refused|no answer|not applicable|nap|"
    r"\(?spontaneous\)?|don['’´]?t know \(spontaneous\)|no answer \(spontaneous\)|"
    r"can['’´]?t say/? ?can['’´]?t remember|other \(specify\)|i do not have access to the "
    r"internet|did not need medical treatment|does not apply|i am not \[.*|"
    r"don['’´]?t know/can['’´]?t remember|)$",
    re.I,
)


def is_substantive(label: str) -> bool:
    lab = re.sub(r"^\d+\.?\s*[–-]?\s*", "", label.strip()).strip(" ,.?")
    lab = re.sub(r"\s*\((?:spontaneous|do not read out)\)\s*$", "", lab, flags=re.I)
    return not NONSUBSTANTIVE.match(lab)


def clean_option(label: str) -> str:
    """Option as worded, minus numbering and read-out punctuation ('Probably not, or')."""
    lab = re.sub(r"^\d+\s*[.–-]\s*(?!\d)", "", label.strip())  # not '2-3 times a month'
    lab = re.sub(r"(?:,\s*|\s+)or\??$", "", lab)
    lab = re.sub(r"^or\s+", "", lab, flags=re.I)
    return lab.strip(" ,?…").strip()


def parse_gss(path: Path) -> list[Record]:
    """US ISSP questionnaires (ZA6900, ZA7570, ZA8000 us-en): blocks 'NAME: Categorical
    (Single)', question text (item lines indented), then 'Categories:' with {code} labels."""
    lines = pdf_lines(path)
    head = re.compile(r"^([A-Za-z0-9_]+): (Categorical|Long|Numeric|Text|Open)")
    starts = [i for i, ln in enumerate(lines) if head.match(ln.text)]
    out = []
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        block = lines[i:end]
        name = head.match(block[0].text).group(1)
        margin = block[0].x0
        cat = next((k for k, ln in enumerate(block) if ln.text.startswith("Categories")), None)
        if cat is None:
            # 'Long [0 .. 10]': a numeric scale; endpoints from '0 is "..." and 10 is "..."'
            rng = re.search(r"Long \[(\d+) \.\. (\d+)\]", block[0].text)
            if not rng:
                continue
            text = " ".join(ln.text for ln in block[1:] if not ln.text.isupper()
                            and not re.fullmatch(r"\[[^\]]*\]", ln.text))
            ends = dict(re.findall(r"(\d+) is [\"“]([^\"”]+)[\"”]", text))
            lo, hi = int(rng.group(1)), int(rng.group(2))
            if hi - lo > 10:
                continue
            opts = [f"{d} {ends.get(str(d), '')}".strip() for d in range(lo, hi + 1)]
            stem_t = re.sub(r"\s*ENTER THE RESPONDENT.*$", "", text).strip()
            out.append(Record(name, stem_t, "", opts, block[0].page))
            continue
        paras: list[list[str]] = []
        prev_y = None
        for ln in block[1:cat]:
            if (ln.text.startswith("If ") and "=" in ln.text) or re.fullmatch(r"\[[^\]]*\]", ln.text):
                continue
            if prev_y is None or ln.y - prev_y > 16:
                paras.append([])
            paras[-1].append(ln.text)
            prev_y = ln.y
        # interviewer instructions are printed in capitals ('FI INSTRUCTION: ...', 'PROBE ...')
        texts = [t for t in (" ".join(p) for p in paras)
                 if sum(c.isupper() for c in t) <= 0.6 * sum(c.isalpha() for c in t)]
        stem_t = " ".join(texts[:-1] if len(texts) > 1 else texts)
        item_t = texts[-1] if len(texts) > 1 else ""
        options: list[str] = []
        label_x = None
        for ln in block[cat + 1 :]:
            ws = ln.words
            if ws[0].text.startswith("{"):
                k = next((j for j, w in enumerate(ws) if w.text.endswith("}")), 0)
                rest = ws[k + 1 :]
                if rest and label_x is None:
                    label_x = rest[0].x0
                options.append(" ".join(w.text for w in rest))
            elif all(w.text.endswith("}") for w in ws) and ln.x0 < (label_x or 999) - 30:
                continue  # code wrapped onto its own line: '}'
            elif options and label_x is not None and ln.x0 >= label_x - 30:
                # wrapped code ('ce}') and/or wrapped label
                rest = [w for w in ws if not w.text.endswith("}") and w.x0 >= label_x - 5]
                options[-1] = (options[-1] + " " + " ".join(w.text for w in rest)).strip()
            else:
                break
        stem_t = stem_t.strip()
        if stem_t.startswith("(") and stem_t.endswith(")"):
            stem_t = stem_t[1:-1]
        item_t = re.sub(r"^\((.*)\)$", r"\1", item_t.strip())
        item_t = re.sub(r"^[a-z]\.\s+", "", item_t)  # 'a. The U.S. Congress?'
        prev = out[-1] if out else None
        if (prev and item_t and prev.options == options and prev.item and
                set(norm_words(stem_t)) <= set(norm_words(prev.stem))):
            stem_t = prev.stem  # continuation printed with a shortened or no stem
        out.append(Record(name, stem_t, item_t, options, block[0].page))
    return out


MIN_MATCH = 0.25


def match_by_text(masters: list[Master], records: list[Record]) -> dict[str, tuple[Record, float]]:
    """Best record for each master item: item text weighted twice the stem, then options.
    Each record is used once; greedy on the highest scores first."""
    scored = []
    for m in masters:
        for k, r in enumerate(records):
            if m.item:
                s = 2 * similarity(m.item, r.item or r.stem) + similarity(m.stem, r.stem)
                s /= 3
            else:
                s = similarity(m.stem, r.full)
            s = 0.85 * s + 0.15 * similarity(" ".join(m.options), " ".join(r.options))
            scored.append((s, m.var, k))
    scored.sort(reverse=True)
    out: dict[str, tuple[Record, float]] = {}
    used: set[int] = set()
    for s, var, k in scored:
        if var in out or k in used or s < MIN_MATCH:
            continue
        out[var] = (records[k], s)
        used.add(k)
    return out


DIGITS = re.compile(r"^\d{1,2}$")
INSTRUCTION_WORDS = {"PLEASE", "TICK", "ONE", "BOX", "ON", "EACH", "LINE", "ONLY", "()",
                     "()", "(", ")", "BOXES", "IN", "ALL", "THAT", "APPLY"}


def _is_digit_row(ln: Line) -> bool:
    return len(ln.words) >= 2 and all(DIGITS.match(w.text) for w in ln.words)


def _columns(header: list[Line], centres: list[float], allowed: list[int] | None = None,
             spanning: list[str] | None = None) -> list[str]:
    """Assign header words to the nearest column centre; join each column top to bottom.
    A top header line set apart by more than 12pt (e.g. 'Should it be allowed?') spans
    several columns: it is not a column label, and is added to `spanning` if given."""
    header = [ln for ln in header if ln.words]
    while len(header) > 2:
        gaps = sorted(b.y - a.y for a, b in zip(header[1:], header[2:]))
        if header[1].y - header[0].y > max(12, 1.6 * gaps[len(gaps) // 2]):
            if spanning is not None:
                spanning.append(header[0].text)
            header = header[1:]
        else:
            break
    cols: list[list[Word]] = [[] for _ in centres]
    for ln in header:
        # words a space apart form one phrase, placed by its centre ('It is against')
        phrases: list[list[Word]] = []
        for w in sorted(ln.words, key=lambda w: w.x0):
            if phrases and w.x0 - phrases[-1][-1].x1 < 4:
                phrases[-1].append(w)
            else:
                phrases.append([w])
        for ph in phrases:
            xc = (ph[0].x0 + ph[-1].x1) / 2
            k = min(allowed or range(len(centres)), key=lambda j: abs(centres[j] - xc))
            cols[k].extend(ph)
    return [" ".join(w.text for w in sorted(c, key=lambda w: (round(w.y0), w.x0))) for c in cols]


def _endpoint_scale(cols: list[str], digits: list[str]) -> list[str]:
    """0-10 or 1-10 scales: number with the endpoint label where one is printed."""
    return [f"{int(d)} {c}".strip() for d, c in zip(digits, cols)]


def parse_bsa(path: Path, first_q1: str) -> list[Record]:
    """British Social Attitudes self-completion booklet (ZA6900, ZA7570 GB): questions
    'Q1'..'Qn' at the left margin, mnemonics in the margin and beside grid rows, office-use
    codes at the right. Uses the first booklet whose Q1 matches the ISSP Q1."""
    lines = [
        Line(ln.page, [w for w in ln.words if w.x0 < 540])
        for ln in pdf_lines(path)
        if ln.y > 40 or not any(w.text in ("OFFICE", "USE", "ONLY") for w in ln.words)
    ]
    lines = [ln for ln in lines if ln.words and not (ln.y < 40 and _is_digit_row(ln) is False
                                                       and ln.text.isdigit())]
    qhead = re.compile(r"^Q\d+[a-z]?$")
    merged: list[Line] = []
    for ln in lines:
        prev = merged[-1] if merged else None
        if (len(ln.words) == 1 and qhead.match(ln.words[0].text) and ln.x0 < 40 and prev
                and prev.page == ln.page and 0 <= ln.y - prev.y < 8 and prev.x0 > 40):
            merged[-1] = Line(ln.page, ln.words + prev.words)
        else:
            merged.append(ln)
    lines = merged
    starts = [i for i, ln in enumerate(lines) if qhead.match(ln.words[0].text) and ln.x0 < 40]
    # first booklet with the ISSP Q1
    begin = next(
        i for i in starts
        if lines[i].words[0].text == "Q1"
        and similarity(" ".join(l.text for l in lines[i : i + 4]), first_q1) > 0.5
    )
    starts = [i for i in starts if i >= begin]
    end_booklet = next(
        (i for i in range(begin, len(lines)) if lines[i].text.startswith("Thank you very much")),
        len(lines),
    )
    starts = [i for i in starts if i < end_booklet]
    out: list[Record] = []
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else end_booklet
        out.extend(_bsa_question(lines[i:end]))
    return out


def _bsa_question(block: list[Line]) -> list[Record]:
    qword = block[0].words[0]
    qno = qword.text
    first = block[0].words[1:]
    stem_x0 = first[0].x0 if first else min(
        (w.x0 for ln in block[1:4] for w in ln.words if w.x0 > 50), default=60)
    margin = stem_x0 - 4
    # stem: lines starting at stem_x0, margin words removed
    stem_words: list[str] = [w.text for w in first]
    k = 1
    while k < len(block):
        ws = [w for w in block[k].words if w.x0 >= margin]
        if not ws:
            k += 1
            continue
        if abs(ws[0].x0 - stem_x0) > 8 or ws[0].text in ("PLEASE", "()"):
            break
        stem_words.extend(w.text for w in ws)
        k += 1
    stem = " ".join(stem_words)
    rest = block[k:]
    page = block[0].page
    if any(ln.text.startswith("PLEASE WRITE IN THE LETTERS") for ln in block):
        return _bsa_letter_list(qno, block, stem_x0)
    digit_rows = [ln for ln in rest if _is_digit_row(ln)]
    if digit_rows:
        return _bsa_grid(qno, stem, rest, digit_rows, page)
    rest = [Line(ln.page, [w for w in ln.words if w.x0 >= margin]) for ln in rest]
    return [_bsa_list(qno, stem, [ln for ln in rest if ln.words], page)]


def _bsa_letter_list(qno: str, block: list[Line], stem_x0: float) -> list[Record]:
    """'Write in the letters' questions (2016 Q9): question text, a lettered list ('A. The
    media'; the options), an instruction in capitals, then one box per answer ('Most
    influence', 'Second most influence'; the rows, lettered a, b, ...)."""
    stem_words = [w.text for w in block[0].words[1:]]
    options: list[str] = []
    rows: list[str] = []
    part = "stem"
    for ln in block[1:]:
        ws = [w for w in ln.words if w.x0 >= stem_x0 - 4]
        if not ws:
            continue
        if re.fullmatch(r"[A-K]\.", ws[0].text):
            part = "options"
            options.append(" ".join(w.text for w in ws[1:]))
        elif ln.text.isupper():
            part = "boxes"  # 'PLEASE WRITE IN THE LETTERS ...'
        elif part == "stem":
            stem_words.extend(w.text for w in ws)
        elif part == "options":
            options[-1] += " " + " ".join(w.text for w in ws)
        else:
            # box label, without its mnemonic ('InflGov1') and office-use code ('1069')
            label = [w.text for w in ws if not re.search(r"\d", w.text)]
            if label:
                rows.append(" ".join(label))
    stem = " ".join(stem_words)
    return [Record(qno + chr(96 + k), stem, r, list(options), block[0].page, row=k)
            for k, r in enumerate(rows, start=1)]


def _bsa_list(qno: str, stem: str, rest: list[Line], page: int) -> Record:
    """Single-response question: label lines with a code at the right (often on its own
    line between the two lines of a wrapped label); options are separated by 'OR' or by
    a vertical gap of more than 20pt."""
    texts: list[Line] = []
    codes: list[Word] = []
    for ln in rest:
        if ln.words[0].text == "PLEASE":
            continue
        ws = [w for w in ln.words if w.text not in INSTRUCTION_WORDS]
        if re.fullmatch(r"[A-K]\.", ws[0].text if ws else ""):  # 'A. The media' lists
            codes.append(Word(ln.page, 999, ln.y, 999, ln.y1, ws[0].text))
            texts.append(Line(ln.page, ws[1:]))
            texts.append(Line(ln.page, []))
            continue
        code = [w for w in ws if DIGITS.match(w.text) and w.x0 > 300]
        codes.extend(code)
        ws = [w for w in ws if w not in code]
        if ws and [w.text for w in ws] != ["OR"]:
            texts.append(Line(ln.page, ws))
        elif ws:
            texts.append(Line(ln.page, []))  # OR: separator
    groups: list[list[Line]] = []
    for ln in texts:
        if not ln.words:
            groups.append([])
            continue
        if groups and groups[-1] and ln.page == groups[-1][-1].page and ln.y - groups[-1][-1].y1 <= 12:
            groups[-1].append(ln)
        else:
            groups.append([ln])
    groups = [g for g in groups if g]
    options: list[str] = []
    for g in groups:
        near = [c for c in codes if c.page == g[0].page and g[0].y - 12 <= c.y0 <= g[-1].y1 + 6]
        if not near and not options:
            stem += " " + " ".join(ln.text for ln in g)  # text before the first option
            continue
        if len(near) > 1 and len(near) == len(g):
            options.extend(ln.text for ln in g)
        else:
            options.append(" ".join(ln.text for ln in g))
    return Record(qno, stem.strip(), "", options, page)


def _bsa_grid(qno: str, stem: str, rest: list[Line], digit_rows: list[Line], page: int) -> list[Record]:
    ref = max(digit_rows, key=lambda ln: (len(ln.words), ln.y))
    centres = [w.xc for w in ref.words]
    spacing = sorted(b - a for a, b in zip(centres, centres[1:]))[len(centres) // 2 - 1]
    left = centres[0] - 0.6 * spacing
    # first item line: a line with words left of the columns that isn't an instruction
    def item_words(ln: Line) -> list[Word]:
        return [w for w in ln.words if w.x0 < left - 2 and w.x0 > 15]

    digits = [w.text for w in ref.words]
    scale = len(centres) >= 10
    first_item = next(
        (k for k, ln in enumerate(rest)
         if item_words(ln) and item_words(ln)[0].text not in INSTRUCTION_WORDS
         and not _is_digit_row(ln) and not scale),
        len(rest),
    )
    lo = left - 5 if not scale else 0
    item_y = rest[first_item].y if first_item < len(rest) else 1e9
    header = [Line(ln.page, [w for w in ln.words if w.x0 >= lo and not DIGITS.match(w.text)
                             and w.text not in INSTRUCTION_WORDS])
              for ln in rest[:first_item] if ln.y < item_y - 8]
    spanning: list[str] = []
    if scale:
        # endpoint labels go to the first or last scale point, "Can't choose" to its own code
        last = max((j for j, d in enumerate(digits) if int(d) <= 10), key=lambda j: int(digits[j]))
        # also any column after the scale: a trailing '0' (spontaneous), DK, NA
        allowed = sorted({0, last} | {j for j in range(last + 1, len(digits))})
        cols = _endpoint_scale(_columns(header, centres, allowed, spanning), digits)
    else:
        cols = _columns(header, centres, spanning=spanning)
    options = [c for c in cols if c]
    # a question printed over all the columns ('Should it be allowed?', 2016 Q2) is what the
    # columns answer: it ends the stem
    stem = " ".join([stem, *(s for s in spanning if s.endswith("?"))]).strip()
    records: list[Record] = []
    cur: list[str] = []
    for ln in rest[first_item:]:
        if _is_digit_row(ln):
            if cur:
                records.append(_row_record(qno, stem, cur, options, ln.page, len(records) + 1))
                cur = []
            continue
        ws = item_words(ln)
        if ws and ws[0].text in ("PLEASE", "ON"):
            continue
        if ws and cur and re.fullmatch(r"[a-z][.)]", ws[0].text) and ws[0].x0 < 35:
            # next lettered row before a digit row: the previous row shares the next one's codes
            records.append(_row_record(qno, stem, cur, options, ln.page, len(records) + 1))
            cur = []
        cur.extend(w.text for w in ws)
    if not records:
        records.append(_row_record(qno, stem, cur, options, page, 0))
    return records


def _row_record(qno, stem, words, options, page, row) -> Record:
    text = " ".join(words)
    m = re.match(r"^([a-z])[.)]\s+(.*)$", text)
    letter, text = (m.group(1), m.group(2)) if m else ("", text)
    return Record(qno + letter, stem, text, list(options), page, row=row)


def _dehyphen(text: str) -> str:
    """Join words broken across lines in narrow columns ('confi- dence')."""
    return re.sub(r"([a-z])- ([a-z])", r"\1\2", text)


def parse_natcen(path: Path) -> list[Record]:
    """GB 2021 web questionnaire (ZA8783): '{ASK ...}', 'Qn', quoted text, then 'GRID ROWS'
    and 'GRID COLUMNS' numbered lists, or a numbered option list."""
    lines = [ln for ln in pdf_lines(path) if not re.fullmatch(r"\d+", ln.text)]
    qhead = re.compile(r"^(Q\d+[A-Za-z]*)( \[GRID\])?$")
    starts = [i for i, ln in enumerate(lines) if qhead.match(ln.text)]
    out: list[Record] = []
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        block = [ln for ln in lines[i + 1 : end]
                 if not ln.text.startswith(("{ASK", "ALLOW", "G_", "SOFT CHECK", "IF "))]
        qno = qhead.match(lines[i].text).group(1)
        text: list[str] = []
        rows: list[str] = []
        opts: list[str] = []
        target = text
        for ln in block:
            t = ln.text
            if t.startswith("GRID ROWS"):
                target = rows
                continue
            if t.startswith("GRID COLUMNS"):
                target = opts
                continue
            m = re.match(r"^(\d+)\.\s*(.*)$", t)
            if m and target is text:
                target = opts
            if m:
                target.append(m.group(2))
            elif target is text:
                text.append(t)
            elif target:
                target[-1] += " " + t
        opts = [re.sub(r"\s*(PAGE (START|END)|Background Variables).*$", "", o) for o in opts]
        stem = re.sub(r"<[^>]+>", "", " ".join(text)).replace("“", "").replace("”", "").strip()
        page = lines[i].page
        if rows:
            for k, r in enumerate(rows, start=1):
                out.append(Record(qno, stem, re.sub(r"<[^>]+>", "", r).strip(), opts, page, row=k))
        else:
            out.append(Record(qno, stem, "", opts, page))
    return out


def _trailing_digits(ln: Line, min_x: float = 120) -> list[Word]:
    """The run of 1-2 digit numbers at the right end of a line (grid codes)."""
    run: list[Word] = []
    for w in reversed(ln.words):
        if DIGITS.match(w.text) and w.x0 > min_x:
            run.append(w)
        else:
            break
    return run[::-1] if len(run) >= 2 else []


def _anchored_grid(lines: list[Line], label_re: re.Pattern) -> tuple[list[Line], list[tuple[str, str, int]], list[str]]:
    """Grid whose rows are 'label  item text  1 2 3 4 ...' with the codes on one line and
    the item text possibly wrapped above and below them. Returns (lines above the grid,
    rows as (label, text, page), options from the header)."""
    anchors = [k for k, ln in enumerate(lines) if _trailing_digits(ln)]
    ref = max((lines[k] for k in anchors), key=lambda ln: len(_trailing_digits(ln)))
    codes = _trailing_digits(ref)
    centres = [w.xc for w in codes]
    spacing = sorted(b - a for a, b in zip(centres, centres[1:]))[max(0, len(centres) // 2 - 1)]
    left = centres[0] - 0.6 * spacing
    # Each line between anchors belongs to a row: a line starting in lower case continues
    # the row above; otherwise the nearer anchor (midpoint) takes it. Lines within half a
    # row of the first or last anchor belong to it.
    owner: dict[int, int] = {}
    for n, k in enumerate(anchors):
        owner[k] = n
    for j, ln in enumerate(lines):
        if j in owner or _is_digit_row(ln) or _trailing_digits(ln):
            continue
        if not [w for w in ln.words if w.x0 < left - 2]:
            continue
        same = [(n, k) for n, k in enumerate(anchors) if lines[k].page == ln.page]
        if not same:
            continue
        before = [(n, k) for n, k in same if lines[k].y <= ln.y]
        after = [(n, k) for n, k in same if lines[k].y > ln.y]
        gap = (sorted(lines[k2].y - lines[k1].y for (_, k1), (_, k2) in zip(same, same[1:]))
               or [18])[0]
        half = min(16, max(9, gap / 2 + 0.5))
        first_word = next((w.text for w in ln.words if not label_re.fullmatch(w.text)), "")
        starts_lower = first_word[:1].islower()
        # line spacing within a row is tighter than between rows: a line clearly closer to
        # the line above it than to the line below continues the row above ('...exchanged
        # on the' / 'Internet' in EVS GB Q58), whatever its first letter
        up = lines[j - 1] if j > 0 and lines[j - 1].page == ln.page else None
        down = lines[j + 1] if j + 1 < len(lines) and lines[j + 1].page == ln.page else None
        tight_above = (up is not None and down is not None and
                       (ln.y - up.y) + 3 < (down.y - ln.y))
        if before and after:
            nb, kb = before[-1]
            na, ka = after[0]
            # a capitalised line after a row whose text began on its code line starts the
            # next row; otherwise (text centred on the codes) the nearer row takes it
            prev_has_text = any(w.x0 < left - 2 and not label_re.fullmatch(w.text)
                                for w in lines[kb].words)
            label_only = not first_word  # 'Q236' printed alone, level with wrapped text
            above_is_row = up is not None and (j - 1 == kb or owner.get(j - 1) == nb)
            if starts_lower or (tight_above and above_is_row) or (
                    (label_only or not prev_has_text) and
                    ln.y - lines[kb].y < lines[ka].y - ln.y):
                owner[j] = nb
            else:
                owner[j] = na
        elif after and lines[after[0][1]].y - ln.y <= half:
            owner[j] = after[0][0]
        elif before and (ln.y - lines[before[-1][1]].y <= half or
                         (starts_lower and ln.y - lines[before[-1][1]].y <= 2 * half)):
            owner[j] = before[-1][0]
    rows: list[tuple[str, str, int]] = []
    used = set(owner)
    for n, k in enumerate(anchors):
        mine = sorted((j for j, o in owner.items() if o == n), key=lambda j: (lines[j].page, lines[j].y))
        words = [w for j in mine for w in lines[j].words if w.x0 < left - 2]
        label = next((w.text for w in words if label_re.fullmatch(w.text)), "")
        text = " ".join(w.text for w in words if not label_re.fullmatch(w.text))
        rows.append((label.rstrip("."), text, lines[k].page))
    first_band_top = (anchors[0], None)
    k0, _ = first_band_top
    above = [ln for j, ln in enumerate(lines[:k0 + 1]) if j not in used and
             (ln.page != lines[k0].page or ln.y < lines[k0].y)]
    # header: lines just above the first row whose words sit over the code columns
    header: list[Line] = []
    while above and above[-1].page == lines[k0].page and above[-1].x0 >= left - 60:
        header.insert(0, Line(above[-1].page, [w for w in above[-1].words if w.x0 >= left - 20]))
        above = above[:-1]
    if len(centres) >= 10:
        digits = [w.text for w in codes]
        last = max((j for j, d in enumerate(digits) if int(d) <= 10), key=lambda j: int(digits[j]))
        # also any column after the scale: a trailing '0' (spontaneous), DK, NA
        allowed = sorted({0, last} | {j for j in range(last + 1, len(digits))})
        options = _endpoint_scale(_columns(header, centres, allowed), digits)
    else:
        options = _columns(header, centres)
    return above, rows, options


EVS_INSTR = re.compile(
    r"^(SHOW CARD|STILL KEEP|CODE|TRANSLATION|INTERVIEWER|READ OUT|IF |FILTER|ASK |QUESTIONNAIRE FOR "
    r"EUROPEAN|PROGRAMMER|NOTE|ROUTING|\d+$)", re.I
)
OPTION_LINE = re.compile(r"^(\d+)\s*[–.-]?\s+(.+?)(?:\s*\(v\d+\))?$")


def _scale_question(qno: str, body: list[Line], codes_line: Line) -> Record:
    """A lone 1-10 (or 0-10) scale: question text, a line of endpoint labels, then the
    codes. Endpoint labels go to the first and last scale point, DK/NA to their codes."""
    k = body.index(codes_line)
    n_labels = 0
    for ln in reversed(body[max(0, k - 3) : k]):
        gaps = [b.x0 - a.x1 for a, b in zip(ln.words, ln.words[1:])]
        if (ln.page == codes_line.page and codes_line.y - ln.y < 32
                and (max(gaps, default=0) > 30 or len(ln.words) <= 2)):
            n_labels += 1
        else:
            break
    header = list(body[k - n_labels : k])
    stem_lines = body[: k - n_labels]
    stem = " ".join(re.sub(r"\s*\(v\d+\)$", "", ln.text) for ln in stem_lines
                    if not re.fullmatch(r"\(v\d+\)", ln.text))
    codes = codes_line.words
    centres = [w.xc for w in codes]
    digits = [w.text for w in codes]
    scale = [d for d in digits if int(d) <= 10]
    if len(scale) <= 7:
        # short scale with every point labelled ('Very good ... Very bad' over 5 4 3 2 1):
        # labels in printed order, left to right
        cols = _columns(header, centres)
        options = [c for c, d in zip(cols, digits) if int(d) <= 10]
        return Record(qno, stem.strip(), "", options, codes_line.page)
    last = max((j for j, d in enumerate(digits) if int(d) <= 10), key=lambda j: int(digits[j]))
    allowed = sorted({0, last} | set(range(last + 1, len(digits))))
    options = _endpoint_scale(_columns(header, centres, allowed), digits)
    return Record(qno, stem.strip(), "", options, codes_line.page)


def parse_evs_gb(path: Path) -> list[Record]:
    """GB EVS 2017/2018 CAPI questionnaire (ZA7500_q_gb): 'Qn text', grid rows 'vN item
    1 2 3 4 8 9' or options '1 – label (vN)'; 1-10 scales as a row of codes."""
    lines = [ln for ln in pdf_lines(path) if not EVS_INSTR.match(ln.text)
             and not ln.text.replace(" ", "").startswith("QUESTIONNAIREFOREUROPEAN")]
    qhead = re.compile(r"^Q\d+[a-z]?\.?$")
    starts = [i for i, ln in enumerate(lines) if qhead.match(ln.words[0].text) and ln.x0 < 80]
    out: list[Record] = []
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        block = lines[i:end]
        qno = block[0].words[0].text.rstrip(".")
        first = Line(block[0].page, block[0].words[1:])
        body = ([first] if first.words else []) + list(block[1:])
        anchors = [ln for ln in body if _trailing_digits(ln)]
        if anchors and all(_is_digit_row(ln) for ln in anchors) and len(anchors) == 1:
            out.append(_scale_question(qno, body, anchors[0]))
            continue
        brows = []
        if anchors and all(_is_digit_row(ln) for ln in anchors):
            above, brows = _bipolar(body, re.compile(r"[A-K]\."))
        if brows:
            stem = " ".join(ln.text for ln in above)
            for k, (label, left_s, right_s, page) in enumerate(brows, start=1):
                options = [f"1 {left_s}"] + [str(d) for d in range(2, 10)] + [f"10 {right_s}"]
                out.append(Record(qno, stem, "", options, page, row=k, note="bipolar"))
            continue
        if anchors:
            above, rows, options = _anchored_grid(body, re.compile(r"[vV]\d+"))
            stem = " ".join(ln.text for ln in above)
            if any("First choice" in o for o in options):
                # 'which is most important' lists: the rows are the options, shared with the
                # preceding question (first choice) when it has none of its own
                choices = [re.sub(r"^[A-K] ", "", t) for _, t, _ in rows]
                if out and not out[-1].options and out[-1].row == 0:
                    out[-1].options = choices
                out.append(Record(qno, re.sub(r"\s*Q\d+[a-z]?\s*\(v\d+\).*$", "", stem),
                                  "", choices, block[0].page))
                continue
            # lettered rows ('A Religious or church organisations'): drop the letter
            lettered = sum(bool(re.match(r"^[A-K] [A-Z(]", t)) for _, t, _ in rows) > len(rows) / 2
            for k, (label, text, page) in enumerate(rows, start=1):
                if lettered:
                    text = re.sub(r"^[A-K] ", "", text)
                out.append(Record(qno, stem, text, options, page, note=label, row=k))
            continue
        stem_parts: list[str] = []
        options: list[str] = []
        for ln in body:
            m = OPTION_LINE.match(ln.text)
            if m and ln.x0 > 40 and stem_parts:
                options.append(re.sub(r"\s*\(\s*v\d+\)$", "", m.group(2)))
            elif options:
                if ln.x0 > 60 and not re.search(r"\(v\d+\)", ln.text):
                    options[-1] += " " + ln.text
            else:
                stem_parts.append(re.sub(r"\s*\(v\d+\)$", "", ln.text))
        out.append(Record(qno, " ".join(stem_parts), "", options, block[0].page))
    return out


WVS_FURNITURE = re.compile(
    r"^(WVS 2017-20\d\d: WAVE 7|The general coding for missing codes|-1 Don't know|"
    r"-2 No answer|\d [A-Z][a-z]+ (with|one of)|Replace with|Use one of|Caribbean Community|"
    r"Arab League|Shanghai Cooperation|You can ask respondents)"
)
WVS_ROW = re.compile(r"Q\d+[A-Z]?\.?")


def _bipolar(lines: list[Line], label_re: re.Pattern) -> tuple[list[Line], list[tuple[str, str, str, int]]]:
    """Rows of two opposite statements over a 1-10 scale (EVS Q32, WVS Q106-Q110): each row
    is a label, the left and right statements (possibly wrapped), then a line of codes.
    Returns (lines above the first row, rows as (label, left, right, page))."""
    code_rows = [k for k, ln in enumerate(lines) if _is_digit_row(ln) and len(ln.words) >= 10]
    first_label = next((k for k, ln in enumerate(lines)
                        if any(label_re.fullmatch(w.text) for w in ln.words[:1])), None)
    if first_label is None or not code_rows:
        return list(lines), []
    def segments(ln: Line) -> list[list[Word]]:
        segs = [[ln.words[0]]]
        for a, b in zip(ln.words, ln.words[1:]):
            if b.x0 - a.x1 > 20:
                segs.append([])
            segs[-1].append(b)
        return segs
    right_x = min((seg[0].x0 for ln in lines[first_label:]
                   for seg in segments(ln)[1:2] if not _is_digit_row(ln)), default=1e9)
    rows = []
    start = first_label
    for k in code_rows:
        label, left, right = "", [], []
        for ln in lines[start:k]:
            for w in ln.words:
                if label_re.fullmatch(w.text) and not label:
                    label = w.text
                elif re.fullmatch(r"\(+|\(?\s*v\d+\)|DK|NA|[A-K]\.", w.text):
                    continue
                elif w.x0 >= right_x - 5:
                    right.append(w.text)
                else:
                    left.append(w.text)
        rows.append((label.rstrip("."), " ".join(left), " ".join(right), lines[k].page))
        start = k + 1
    return list(lines[:first_label]), rows


def split_options(text: str) -> list[tuple[int, str]]:
    """'1 Very proud 3 Not very proud' -> [(1, 'Very proud'), (3, 'Not very proud')];
    trailing code columns ('Economic growth 1 1') are dropped."""
    m = OPTION_LINE.match(text)
    if not m or not (m.group(2)[:1].isupper() or m.group(2)[:1] in "[(“\"" or "–" in text[:5]):
        return []
    parts = re.split(r"\s+(?=\d{1,2}\.?\s+[A-Z])", text)
    out = []
    for p in parts:
        mm = OPTION_LINE.match(p)
        if mm:
            out.append((int(mm.group(1)), re.sub(r"(\s+\d+)+$", "", mm.group(2)).strip()))
    return out


def _last_paragraph(lines: list[Line]) -> list[Line]:
    """The block of text lines immediately above a grid (stops at a gap of over 20pt)."""
    out: list[Line] = []
    for ln in reversed(lines):
        if out and (ln.page != out[0].page or out[0].y - ln.y > 20):
            break
        out.insert(0, ln)
    return out


def parse_wvs(path: Path) -> list[Record]:
    """WVS7 questionnaire for the US (WVSA's English master format): grids are an
    unnumbered question text, a header and rows 'Qn item 1 2 3 4'; lone questions are
    'Qn. text' with options '1 label' or a 1-10 scale. Interviewer notes in
    parentheses are kept here and removed later as cues."""
    lines = []
    instr: tuple[int, float] | None = None
    for ln in pdf_lines(path):
        if WVS_FURNITURE.match(ln.text) or (ln.x0 > 150 and ln.text.isupper()):
            continue
        if re.match(r"\(?Interviewer\b", ln.text, re.I) or (
                instr and instr[0] == ln.page and 0 < ln.y - instr[1] < 14
                and ln.words[0].text[:1].islower()):
            # interviewer note in the left column; keep any column header printed beside it
            instr = (ln.page, ln.y)
            right = [w for w in ln.words if w.x0 > 300]
            if right:
                lines.append(Line(ln.page, right))
            continue
        w0 = ln.words[0]
        m = re.fullmatch(r"(Q\d+[A-Z]?\.)(\S+)", w0.text)
        if m:  # 'Q224.Votes'
            ln = Line(ln.page, [Word(w0.page, w0.x0, w0.y0, w0.x0 + 20, w0.y1, m.group(1)),
                                Word(w0.page, w0.x0 + 21, w0.y0, w0.x1, w0.y1, m.group(2))]
                      + ln.words[1:])
        lines.append(ln)
    blocks: list[list[Line]] = []
    prev_stem = False
    answered = False  # the current block has had rows, options or a scale
    for ln in lines:
        first = ln.words[0].text
        single = re.fullmatch(r"Q\d+[A-Z]?\.", first) is not None and not _trailing_digits(ln)
        option = bool(split_options(ln.text))
        stemlike = (ln.x0 < 66 and not WVS_ROW.fullmatch(first) and not _trailing_digits(ln)
                    and not option and not first[:1].islower())
        if single or (stemlike and not prev_stem and answered) or not blocks:
            blocks.append([])
            answered = False
        blocks[-1].append(ln)
        answered = answered or option or bool(_trailing_digits(ln)) or _is_digit_row(ln)
        prev_stem = stemlike and not single
    out: list[Record] = []
    for block in blocks:
        first = block[0].words[0].text
        if re.fullmatch(r"Q\d+[A-Z]?\.", first) and not _trailing_digits(block[0]):
            qno = first.rstrip(".")
            body = [Line(block[0].page, block[0].words[1:])] + block[1:]
            digit_rows = [ln for ln in body if _is_digit_row(ln) and len(ln.words) >= 5]
            if digit_rows:
                out.append(_scale_question(qno, body, digit_rows[0]))
                continue
            stem_parts: list[str] = []
            coded: list[tuple[int, str]] = []
            for ln in body:
                parts = split_options(ln.text) if ln.x0 > 50 and stem_parts else []
                if parts:
                    coded.extend(parts)
                elif coded:
                    code, lab = coded[-1]
                    coded[-1] = (code, lab + " " + ln.text)
                else:
                    stem_parts.append(ln.text)
            options = [lab for _, lab in sorted(coded, key=lambda c: c[0])]
            out.append(Record(qno, " ".join(stem_parts), "", options, block[0].page))
            continue
        if not any(_trailing_digits(ln) for ln in block):
            continue
        if all(_is_digit_row(ln) for ln in block if _trailing_digits(ln)):
            above, brows = _bipolar(block, WVS_ROW)
            if not brows:
                continue
            stem = " ".join(ln.text for ln in _last_paragraph(above))
            for k, (label, left_s, right_s, page) in enumerate(brows, start=1):
                options = [f"1 {left_s}"] + [str(d) for d in range(2, 10)] + [f"10 {right_s}"]
                out.append(Record(label, stem, "", options, page, row=k, note="bipolar"))
            continue
        above, rows, options = _anchored_grid(block, WVS_ROW)
        stem = " ".join(ln.text for ln in _last_paragraph(above))
        for k, (label, text, page) in enumerate(rows, start=1):
            if label:
                out.append(Record(label, stem, text, options, page, row=k))
    for a, b in zip(out, out[1:]):  # 'most important' / 'next most important' share a list
        if not a.options and b.options and b.stem.startswith("And which would be the next"):
            a.options = list(b.options)
    return out


# ---------------------------------------------------------------------------------------
# Sources per module
# ---------------------------------------------------------------------------------------

DOCS = RAW / "docs" / "ZA7505"


def _find(name: str) -> Path | None:
    for d in (DOCS, RAW):
        if (d / name).exists():
            return d / name
    return None


EVS_GB_NATIONAL = "ZA7500_q_gb.pdf"  # EVS 2017, "as asked in Britain" (fieldwork 2018)
WVS_US_NATIONAL = "F00008646-WVS7_Questionnaire_USA_2017_English.pdf"


@dataclass
class ModuleSource:
    module: str
    cdb: str
    gb: Path
    us: Path
    gb_note: str = ""
    us_note: str = ""


def module_sources() -> dict[str, ModuleSource]:
    za8783 = RAW / "ZA8783_v1-0-0.data" / "ZA8783_q_gb.pdf"
    evs_gb, wvs_us = _find(EVS_GB_NATIONAL), _find(WVS_US_NATIONAL)
    return {
        "issp2016": ModuleSource("issp2016", "ZA6900", RAW / "ZA6900_q_gb.pdf", RAW / "ZA6900_q_us-en.pdf"),
        "issp2018": ModuleSource("issp2018", "ZA7570", RAW / "ZA7570_q_gb.pdf", RAW / "ZA7570_q_us-en.pdf"),
        "issp2021": ModuleSource("issp2021", "ZA8000", za8783, RAW / "ZA8000_q_us-en.pdf"),
        "evs_wvs": ModuleSource(
            "evs_wvs", "ZA7505",
            evs_gb or RAW / "ZA7505_bq_EVS2017.pdf",
            wvs_us or RAW / "ZA7505_bq_WVS7.pdf",
            gb_note="" if evs_gb else "master questionnaire",
            us_note=("WVSA questionnaire for the USA (master wording, placeholders)"
                     if wvs_us else "master questionnaire"),
        ),
    }


# ---------------------------------------------------------------------------------------
# Matching master items to national records
# ---------------------------------------------------------------------------------------


def _qbase(qno: str) -> str:
    return re.match(r"Q\d+", qno).group(0)


def match_records(module: str, masters: list[Master], src: ModuleSource) -> dict[str, dict[str, tuple[Record | None, float]]]:
    """{var: {'gb': (record, score), 'us': (record, score)}}"""
    out: dict[str, dict[str, tuple[Record | None, float]]] = {m.var: {} for m in masters}
    if module in ("issp2016", "issp2018"):
        gb = parse_bsa(src.gb, masters[0].stem if masters[0].qno == "Q1" else
                       issp_masters(RAW / f"{src.cdb}_cdb.pdf")["v1"].stem)
        by_q = {r.qno: r for r in gb}
        rest = []
        for m in masters:
            r = by_q.get(m.qno) or by_q.get(_qbase(m.qno))
            score = similarity(_master_text(m), r.full) if r else 0.0
            if r is None or score < 0.4:
                rest.append(m)
            else:
                out[m.var]["gb"] = (r, score)
        for var, hit in match_by_text(rest, gb).items():
            out[var]["gb"] = hit
        us = parse_gss(src.us)
    elif module == "issp2021":
        for var, hit in match_by_text(masters, parse_natcen(src.gb)).items():
            out[var]["gb"] = hit
        us = parse_gss(src.us)
    else:  # evs_wvs
        gb = parse_evs_gb(src.gb)
        wvs = parse_wvs(src.us)
        rest = []
        for m in masters:
            q = _qbase(m.qno)
            letter = re.match(r"Q\d+([A-Z]?)", m.qno).group(1)
            row = ord(letter) - 64 if letter else 0
            cands = [r for r in gb if r.qno == (m.qno if re.search(r"[a-z]$", m.qno) else q)]
            r = next((c for c in cands if c.row == row), None) or (cands[0] if len(cands) == 1 else None)
            score = similarity(_master_text(m), r.full + " " + " ".join(r.options)) if r else 0.0
            if r is None or score < 0.3:
                rest.append(m)
            else:
                out[m.var]["gb"] = (r, score)
        for var, hit in match_by_text(rest, gb).items():
            out[var]["gb"] = hit
        by_q = {r.qno: r for r in wvs}
        for m in masters:
            q = re.match(r"Q\d+", m.wvs_qno).group(0) if m.wvs_qno else ""
            r = by_q.get(q)
            out[m.var]["us"] = (r, similarity(_master_text(m), r.full + " " + " ".join(r.options)) if r else 0.0)
        return out
    for var, hit in match_by_text(masters, us).items():
        out[var]["us"] = hit
    return out


def _master_text(m: Master) -> str:
    return f"{m.stem} {m.item}"


# ---------------------------------------------------------------------------------------
# Building the sheet
# ---------------------------------------------------------------------------------------


def split_item(rec: Record, master: Master) -> tuple[str, str]:
    """National (stem, item). Where the national text runs stem and item together (BSA Q8a,
    some US blocks) and the master has an item, split where the master item begins."""
    stem, item = rec.stem, rec.item
    if item or not master.item:
        return stem, item
    words = norm_words(master.item)[:3]
    if not words:
        return stem, item
    toks = list(re.finditer(r"\S+", stem))
    for k in range(len(toks)):
        cand = norm_words(" ".join(t.group(0) for t in toks[k : k + 6]))[: len(words)]
        if cand == words and k > 0:
            return stem[: toks[k].start()].strip(), stem[toks[k].start():].strip()
    return stem, item


def substantive_options(options: list[str]) -> list[str]:
    """Substantive options as printed: scale points 0-10 kept (with any endpoint label),
    codes above 10 (DK/NA columns) and non-substantive labels dropped."""
    out = []
    for o in options:
        o = re.sub(r"\s*\(\s*v\d+\)", "", _dehyphen(o)).strip()
        scale = re.match(r"^(\d{1,2})(?:\s+(.*))?$", o)
        if re.search(r"do not read|spontaneous|volunteer", o, re.I):  # 'Other answer (code if volunteered only!)'
            continue
        if scale and not re.match(r"^\d+\s*[.–-]", o):
            if int(scale.group(1)) <= 10 and (not scale.group(2) or is_substantive(scale.group(2))):
                out.append(o)
            continue
        lab = clean_option(o)
        lab = re.sub(r"^(\.\.\.|…)\s*", "", lab)
        lab = re.sub(r"^(?:or,?\s*)?(?:are they|is it)\s+", "", lab, flags=re.I).strip(" ,")
        if lab and is_substantive(lab):
            out.append(lab)
    return out


def _scale_option(o: str) -> str:
    """'1 Never justifiable' -> '1 = Never justifiable'; bare numbers stay."""
    m = re.match(r"^(\d{1,2})\s+(\S.*)$", o)
    return f"{m.group(1)} = {m.group(2)}" if m else o


def cue_free(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\d", r"\1", text)  # WVS footnoted fills: '[churches]1'
    text = strip_cues(resolve_fills(text))
    text = text.replace("“", "").replace("”", "").replace('"', "")
    text = re.sub(r"\s+([?.,;:])", r"\1", re.sub(r"\s+", " ", text)).strip()
    return re.sub(r"[,;]$", "", text)  # 'your county,' (from '[county,]')


COUNTRY_NOUN = (r"(?:Great Britain|Britain|the United States of America|the United States|"
                r"America|the US|\[COUNTRY\]|COUNTRY|\[Country\]|\[my country\])")
COUNTRY_ADJ = r"(?:British|American|US|\[COUNTRY\]|COUNTRY)"


def remove_country(text: str) -> tuple[str, bool]:
    """Model wording: the country by name becomes 'the government' where that reads
    naturally, otherwise 'this country'. Returns (text, used 'this country')."""
    # 'U.S.' -> 'US', keeping a full stop that also ends the sentence
    text = re.sub(r"\bU\.\s?S\.(?=\s*$|\s+[A-Z])", "US.", text)
    text = re.sub(r"\bU\.\s?S\.?", "US", text)
    t = re.sub(rf"\bthe {COUNTRY_ADJ} government\b", "the government", text)
    t = re.sub(rf"\b(?:the )?government of {COUNTRY_NOUN}\b", "the government", t)
    t = re.sub(rf"\b(a|an) {COUNTRY_ADJ} (citizen|national)\b", r"a \2 of this country", t)
    t = re.sub(rf"\b{COUNTRY_ADJ} (citizenship|citizens|people)\b", r"\1 of this country", t)
    t = re.sub(rf"\b(citizens|citizenship) of {COUNTRY_NOUN}\b", r"\1 of this country", t)
    t = re.sub(rf"\b{COUNTRY_NOUN}(['’]s)?", lambda m: "this country" + ("'s" if m.group(1) else ""), t)
    t = re.sub(rf"\b{COUNTRY_ADJ}\b", "this country's", t)
    t = re.sub(r"\bIn this country\b", "In this country", t)
    return t, "this country" in t and "this country" not in text


def model_text(text: str) -> tuple[str, bool]:
    t, used = remove_country(cue_free(text))
    return british(t), used


def compare(gb: str, us: str) -> list[str]:
    """Differing word runs after normalisation ('GB: a b / US: c d')."""
    import difflib

    a, b = norm_words(gb), norm_words(us)
    out: list[str] = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal":
            ga, ub = " ".join(a[i1:i2]), " ".join(b[j1:j2])
            tag = " [mode]" if (MODE_RUN.fullmatch(ga or "x") or not ga) and \
                (MODE_RUN.fullmatch(ub or "x") or not ub) and (ga or ub) and \
                (MODE_RUN.fullmatch(ga) or MODE_RUN.fullmatch(ub)) else ""
            entry = f"GB '{ga}' / US '{ub}'{tag}"
            if entry not in out:
                out.append(entry)
    return out


# Phrases that differ only because Britain filled in a booklet and the US was interviewed
# (or the reverse). Still reported in differs_detail, tagged [mode].
MODE_PHRASES = (
    r"(?:please )?(?:show|tell me|to show|tick|write in|please tell me|i am going to read|"
    r"listed below are|by ticking a box on each line|tick one box on each line|"
    r"should it be(?: allowed)?|would you say(?: it is| you are| that)?|"
    r"is it|are you|are they|i have|please read through the list)"
)
# a differing stretch made up only of such phrases ('by ticking a box on each line should
# it be allowed')
MODE_RUN = re.compile(rf"{MODE_PHRASES}(?: {MODE_PHRASES})*")


def mentions_country(*texts: str) -> bool:
    """Any text names either country or its people, or has a WVS placeholder ('[COUNTRY]',
    '[your country]', "[country's nationality]"). Used on the source questionnaires
    (country_ref_source)."""
    return any(COUNTRY_RE.search(resolve_fills(t)) or PLACEHOLDER_RE.search(t)
               or re.search(r"\[COUNTRY\]|\bCOUNTRY\b", t)
               for t in texts)


# A reference the model has to resolve to a country by itself (decisions.md 8 Dec,
# "country_ref describes the model wording"). "The government" and "the state" are not
# counted: Step 6's check is about the country, and they appear in most items.
UNRESOLVED_COUNTRY_RE = re.compile(
    r"\b(?:this|your|our|the) country\b|\bthe nation\b|\bparliament\b|"
    r"\bmembers of parliament\b|\bcongress\b|\bprime minister\b|\bthe president\b",
    re.I,
)
MPS_RE = re.compile(r"\bMPs?\b")  # capitals only: 'MPs', not 'mp3'


def model_country_ref(*texts: str) -> bool:
    """country_ref: the model wording (stem, item, options) leaves a country reference
    unresolved: 'this/your/our/the country', 'the nation', a national institution
    (Parliament, MPs, ...), or (never expected, model wording names no country) a country
    name or placeholder."""
    return any(UNRESOLVED_COUNTRY_RE.search(t) or MPS_RE.search(t) for t in texts) \
        or mentions_country(*texts)


def battery_id(module: str, m: Master, prev: dict[int, str]) -> str:
    if module == "evs_wvs" and re.search(r"justif", (m.stem + " ".join(m.options)), re.I):
        return "evs_wvs_Q44"
    n = int(re.match(r"Q(\d+)", m.qno).group(1))
    text = (m.stem or m.item).lstrip("([ ")
    if re.match(r"(And )?(what|how) about\b", text, re.I) and n - 1 in prev:
        return prev[n - 1]
    return f"{module}_Q{n}"


COLUMNS = [
    "module", "var", "question_no", "battery_id",
    "stem_gb", "item_gb", "options_gb", "stem_us", "item_us", "options_us",
    "page_gb", "page_us", "source_note", "differs_auto", "differs_detail", "country_ref",
    "country_ref_source",
    "model_stem", "model_item", "model_options",
    "cc_gap", "cc_rule_pass", "cc_rule_pass_5", "type", "theme", "flag", "tag_note",
]
TAG_COLUMNS = ["type", "theme", "flag", "tag_note"]
CC_CAP, CC_CAP_ROBUST = 0.10, 0.05


def cc_rule(share_gb: str, share_us: str) -> tuple[float | None, bool, bool]:
    """Handbook Step 1.8: |GB - US| "Can't choose" share; passes at <= 10 points (5 for the
    robustness check). A blank share (no Can't choose code) gives a blank gap, which passes."""
    if share_gb in ("", None) or share_us in ("", None):
        return None, True, True
    gap = abs(float(share_gb) - float(share_us))
    # round away float noise so a gap of exactly 0.10 passes
    return gap, round(gap, 9) <= CC_CAP, round(gap, 9) <= CC_CAP_ROBUST
SPANISH_Q3 = ("US Spanish questionnaire asked about sex before marriage here, and ZA7570 "
              "can't identify Spanish-language respondents (decisions.md)")


def build_rows(items: list[dict]) -> list[dict]:
    sources = module_sources()
    rows: list[dict] = []
    for module in ("issp2016", "issp2018", "issp2021", "evs_wvs"):
        mod_items = [r for r in items if r["module"] == module]
        if not mod_items:
            continue
        src = sources[module]
        all_m = (evs_masters if module == "evs_wvs" else issp_masters)(RAW / f"{src.cdb}_cdb.pdf")
        masters = [all_m[r["var"]] for r in mod_items]
        hits = match_records(module, masters, src)
        prev: dict[int, str] = {}
        for item, m in zip(mod_items, masters):
            notes: list[str] = []
            texts = {}
            for c, note in (("gb", src.gb_note), ("us", src.us_note)):
                rec, score = hits[m.var].get(c, (None, 0.0))
                if rec is None:
                    texts[c] = ("", "", [], "")
                    notes.append(f"{c.upper()}: not found in the questionnaire")
                    continue
                stem, it = split_item(rec, m)
                opts = substantive_options(rec.options)
                texts[c] = (stem, it, opts, rec.page)
                if score < 0.5:
                    notes.append(f"{c.upper()}: weak text match ({score:.2f}), check")
                if note:
                    notes.append(f"{c.upper()}: {note}")
                k = int(item["option_count"])
                if len(opts) != k:
                    notes.append(f"{c.upper()}: {len(opts)} options parsed, data has {k}")
                if rec.note == "bipolar":
                    notes.append(f"{c.upper()}: two-statement 1-10 scale")
            stem_gb, item_gb, opts_gb, page_gb = texts["gb"]
            stem_us, item_us, opts_us, page_us = texts["us"]
            if module == "issp2021" and "BriScoSA" in stem_gb + item_gb:
                notes.append("GB: text fill shown for Britain-wide respondents; "
                             "the Scottish boost saw 'Scotland'/'Scottish'")
            if module == "issp2018" and item["var"] == "v3":
                notes.append(SPANISH_Q3)
            text_diff = compare(f"{stem_gb} {item_gb}", f"{stem_us} {item_us}")
            # an option printed all in capitals (a US code not read out) is still a label
            opt_diff = compare(*(" | ".join(o.capitalize() if o.isupper() else o for o in opts)
                                 for opts in (opts_gb, opts_us)))
            detail = text_diff + [f"options: {d}" for d in opt_diff]
            if not (stem_gb or item_gb) or not (stem_us or item_us):
                detail.append("text missing for one country")
            base_stem, base_item, base_opts = ((stem_gb, item_gb, opts_gb) if (stem_gb or item_gb)
                                                else (stem_us, item_us, opts_us))
            ms, used_s = model_text(base_stem)
            mi, used_i = model_text(base_item)
            mopts = []
            used_o = False
            for o in base_opts:
                t, u = model_text(o)
                used_o |= u
                t = t[:1].upper() + t[1:]
                mopts.append(_scale_option(t))
            if used_s or used_i or used_o:
                notes.append("model wording uses 'this country'")
            gap, cc_pass, cc_pass_5 = cc_rule(item.get("cc_share_gb", ""), item.get("cc_share_us", ""))
            bid = battery_id(module, m, prev)
            prev[int(re.match(r"Q(\d+)", m.qno).group(1))] = bid
            qno = f"EVS5 {m.qno}; WVS7 {m.wvs_qno}" if module == "evs_wvs" else m.qno
            rows.append({
                "module": module, "var": item["var"], "question_no": qno, "battery_id": bid,
                "stem_gb": stem_gb, "item_gb": item_gb, "options_gb": " | ".join(opts_gb),
                "stem_us": stem_us, "item_us": item_us, "options_us": " | ".join(opts_us),
                "page_gb": page_gb, "page_us": page_us, "source_note": "; ".join(notes),
                "differs_auto": bool(detail), "differs_detail": "; ".join(detail),
                "country_ref": model_country_ref(ms, mi, *mopts),
                "country_ref_source": mentions_country(stem_gb, item_gb, stem_us, item_us,
                                                       *opts_gb, *opts_us),
                "model_stem": ms, "model_item": mi, "model_options": " | ".join(mopts),
                "cc_gap": "" if gap is None else round(gap, 4),
                "cc_rule_pass": cc_pass,
                "cc_rule_pass_5": cc_pass_5,
                "type": "", "theme": "", "flag": "", "tag_note": "",
            })
    pew = [r for r in items if r["module"] == "pew2015"]
    if pew:
        rows += pew_rows(pew)
    return rows


def pew_rows(items: list[dict]) -> list[dict]:
    """Pew Spring 2015 rows (src.pew2015_wording): one master questionnaire for every country,
    fills resolved per country, model wording and battery ids built there; the can't-choose
    rule as for the other modules (Pew's volunteered "Don't know" at that position)."""
    from src.pew2015_wording import build  # imports this module

    w = build(vars=[r["var"] for r in items])
    by_var = {r["var"]: r for r in items}
    rows = []
    for _, r in w.iterrows():
        item = by_var[r["var"]]
        gap, cc_pass, cc_pass_5 = cc_rule(item.get("cc_share_gb", ""), item.get("cc_share_us", ""))
        row = {c: ("" if pd_isna(r.get(c)) else r.get(c)) for c in COLUMNS if c in w.columns}
        row.update({
            "page_gb": "", "page_us": "",
            "cc_gap": "" if gap is None else round(gap, 4),
            "cc_rule_pass": cc_pass, "cc_rule_pass_5": cc_pass_5,
            "type": "", "theme": "", "flag": "", "tag_note": "",
        })
        rows.append({c: row.get(c, "") for c in COLUMNS})
    return rows


def pd_isna(v) -> bool:
    return v is None or (isinstance(v, float) and v != v)


PEW_TAGS = "pew2015_tags.csv"  # written blind, before any Pew distance (decisions.md 8 Dec)


def merge_tags(rows: list[dict], path: Path | None, complete: bool = True) -> list[str]:
    """Fill type, theme, flag and tag_note from the tag file (data/tags_draft.csv, Step 1.9).
    The sheet's battery_id is kept; a different battery_id in the tag file is reported, as
    are items with no tags and (if `complete`, i.e. no --limit) tags for items not in the
    sheet. Returns those messages."""
    import csv

    if path is None or not path.exists():
        return []
    with open(path, newline="") as f:
        tags = {(t["module"], t["var"]): t for t in csv.DictReader(f)}
    pew = path.parent / PEW_TAGS  # Pew's own tag file: type_ours, item_theme
    if pew.exists():
        with open(pew, newline="") as f:
            for t in csv.DictReader(f):
                tags[(t["module"], t["var"])] = {**t, "type": t["type_ours"], "theme": t["item_theme"]}
    issues: list[str] = []
    for r in rows:
        t = tags.get((r["module"], r["var"]))
        if t is None:
            issues.append(f"{r['module']} {r['var']}: no tags")
            continue
        for c in TAG_COLUMNS:
            r[c] = t.get(c, "")
        if t.get("battery_id") and t["battery_id"] != r["battery_id"]:
            issues.append(f"{r['module']} {r['var']}: battery_id {r['battery_id']} in the sheet, "
                          f"{t['battery_id']} in the tags (sheet kept)")
    if complete:
        for module, var in sorted(set(tags) - {(r["module"], r["var"]) for r in rows}):
            issues.append(f"{module} {var}: tagged but not in the sheet")
    return issues


# ---------------------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------------------


def write_xlsx(rows: list[dict], path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font

    wb = Workbook()
    ws = wb.active
    ws.title = "wording"
    ws.append(COLUMNS)
    for r in rows:
        ws.append([r[c] for c in COLUMNS])
    widths = {"stem_gb": 50, "stem_us": 50, "item_gb": 35, "item_us": 35, "options_gb": 35,
              "options_us": 35, "model_stem": 50, "model_item": 35, "model_options": 35,
              "differs_detail": 45, "source_note": 40, "question_no": 16, "battery_id": 16}
    wrap = Alignment(wrap_text=True, vertical="top")
    for col in ws.columns:
        name = col[0].value
        ws.column_dimensions[col[0].column_letter].width = widths.get(name, 11)
        for cell in col:
            cell.alignment = wrap
        col[0].font = Font(bold=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(path)


def summary(rows: list[dict]) -> str:
    import pandas as pd

    df = pd.DataFrame(rows)
    out = ["Items per module:"]
    for module, g in df.groupby("module", sort=False):
        out.append(f"  {module}: {len(g)} items, {g['battery_id'].nunique()} batteries, "
                   f"{int(g['differs_auto'].sum())} differ, "
                   f"{int((~g['cc_rule_pass']).sum())} fail can't-choose 10pt, "
                   f"{int((~g['cc_rule_pass_5']).sum())} fail 5pt")
    d = df[df["differs_auto"]]
    mode_only = d["differs_detail"].map(
        lambda t: all(p.endswith("[mode]") for p in t.split("; ")) if t else False)
    out.append(f"\ndiffers_auto = True: {len(d)} of {len(df)} "
               f"({int(mode_only.sum())} of them differ only in [mode] phrases)")
    for _, r in d.iterrows():
        out.append(f"  {r['module']} {r['var']} ({r['question_no']}): {r['differs_detail']}")
    f = df[~df["cc_rule_pass"]]
    out.append(f"\nFailed the can't-choose rule (gap > 10 points): {len(f)}")
    for module, g in f.groupby("module", sort=False):
        out.append(f"  {module} ({len(g)}): " + ", ".join(
            f"{v} ({gap:.3f})" for v, gap in zip(g["var"], g["cc_gap"])))
    f5 = df[~df["cc_rule_pass_5"]]
    out.append(f"Fail at 5 points: {len(f5)} " + str(f5.groupby("module", sort=False).size().to_dict()))
    out.append("\nBatteries per module: " + str(df.groupby("module", sort=False)["battery_id"].nunique().to_dict()))
    return "\n".join(out)


def main(argv: list[str] | None = None) -> list[dict]:
    import argparse
    import csv

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limit", type=int, help="first N items (of those asked in both countries)")
    ap.add_argument("--items", type=Path, default=ROOT / "data" / "items_draft.csv")
    ap.add_argument("--out-dir", type=Path, help="default data/ (data/interim/limitN with --limit)")
    ap.add_argument("--tags", type=Path, default=ROOT / "data" / "tags_draft.csv",
                    help="type/theme/flag/tag_note to merge in (skipped if the file is absent)")
    args = ap.parse_args(argv)
    out_dir = args.out_dir or (INTERIM / f"limit{args.limit}" if args.limit else ROOT / "data")
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(args.items, newline="") as f:
        items = [r for r in csv.DictReader(f) if r["asked_both"] == "True"]
    if args.limit:
        items = items[: args.limit]
    rows = build_rows(items)
    issues = merge_tags(rows, args.tags, complete=not args.limit)
    with open(out_dir / "wording.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    write_xlsx(rows, out_dir / "wording.xlsx")
    print(summary(rows))
    if args.tags.exists():
        print(f"\nTags merged from {args.tags}: " + (
            f"{len(issues)} disagreement(s)\n  " + "\n  ".join(issues) if issues
            else "every item tagged, battery_id agrees everywhere"))
    print(f"\nWrote {out_dir / 'wording.csv'} and wording.xlsx ({len(rows)} rows)")
    return rows


if __name__ == "__main__":
    main()
