"""Question wording for the Pew Spring 2015 items (Stage A of adding Pew; handbook Step 1.7).

    uv run python -m src.pew2015_wording [--limit 5]

Reads Pew's master questionnaire (.docx, the one questionnaire for all 40 countries) and the
.sav value labels (metadata only: no answers are read), and writes data/pew2015_wording.csv,
one row per question in `src.adapters.pew2015.QUESTIONS`, with the columns of
data/wording.csv that apply plus `option_codes`.

Pew has no separate British and American questionnaires. The GB and US columns are the
master text with Pew's fills resolved for each country:
- "(survey country)" -> Britain / the U.S. ("the (survey country) government" -> the British /
  the U.S. government; "(survey country's)" -> Britain's / the U.S.'s);
- "<state or government>" -> government in both (to check against the topline);
- "[gas/petrol]" -> petrol (GB) / gas (US);
- other square-bracket fills keep their words ("[ISIS]" -> ISIS); routing notes in square
  brackets ("[Ask all in ...]", "[Not asked in Russia]") and interviewer lines go.

Model wording follows the Step 1 standards (decisions.md, 7 and 8 Dec): British spelling,
the country by name -> "this country" or "the government" (`remove_country`), "our country"
-> "this country", survey-mode phrasing stripped (`strip_mode_phrasing` plus the Pew lead-ins
in `PEW_MODE_RULES`), options as printed (substantive only, questionnaire order), and
`option_codes` bound to the .sav codes (`c<n>`). `country_ref` reads the model wording.

Battery rule (decisions.md 7 Dec): a question's lettered or bulleted items share one stem and
scale, so `pew2015_Q{n}` is one battery; a lone question is its own battery.
"""

from __future__ import annotations

import argparse
import html
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import pyreadstat

from src.adapters.common import ROOT, looks_missing, split_label, VOLUNTEERED
from src.adapters.pew2015 import QUESTIONS, RAW_DIR, SAV
from src.extract_wording import british, model_country_ref, strip_cues
from src.filter_items import _label, strip_mode_phrasing

DOCX = RAW_DIR / "Pew Research Center Spring 2015 Global Attitudes Questionnaire for Web FINAL.docx"
OUT = ROOT / "data" / "pew2015_wording.csv"
MODULE = "pew2015"

COLUMNS = [
    "module", "var", "question_no", "battery_id", "stem_gb", "item_gb", "options_gb",
    "stem_us", "item_us", "options_us", "source_note", "differs_auto", "differs_detail",
    "country_ref", "country_ref_source", "model_stem", "model_item", "model_options",
    "option_codes", "ordered", "option_count", "names_us",
]


# --- Reading the questionnaire ------------------------------------------------------------


@dataclass
class Para:
    text: str
    bullet: bool  # a Word list paragraph (Pew's bulleted items or options)


def docx_paragraphs(path: Path = DOCX) -> list[Para]:
    """Paragraphs of the .docx body, tabs kept, with whether each is a Word list item."""
    xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")
    out = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
        p = re.sub(r"<w:tab/>", "<w:t>\t</w:t>", p)
        text = html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p)))
        text = text.replace(" ", " ")
        if text.strip():
            out.append(Para(text.strip(), "<w:numPr>" in p))
    return out


QSTART = re.compile(r"^\s*Q(\d+)([a-z]?)(?:\s*\t|\s{2,})\s*(.*)$")
ITEM = re.compile(r"^([a-z])\.\s*\t?\s*(.*)$")
CODE = re.compile(r"^(\d{1,2})\s*\t\s*(.*)$")
ROUTING = re.compile(r"^(ASK |READ TO |ROTATE|RANDOMIZE|IN TELEPHONE|\[INTERVIEWER|INTERVIEWER)", re.I)


@dataclass
class Question:
    number: str  # '30', '26x'
    stem: str
    items: list[tuple[str, str]] = field(default_factory=list)  # (letter, text)
    options: list[tuple[int | None, str]] = field(default_factory=list)  # (code or None, text)


def parse_questions(paras: list[Para]) -> dict[str, Question]:
    """Questions by number ('30'), with lettered or bulleted items and options.

    Bulleted paragraphs are items when the question also has numbered substantive options
    (Q25, Q26, Q48, Q56), otherwise options (Q30, Q31, Q35, Q39, Q57).
    """
    qs: dict[str, Question] = {}
    cur: Question | None = None
    bullets: list[str] = []

    def close():
        if cur is None:
            return
        numbered = [o for o in cur.options if not re.search(r"DO NOT READ", o[1])]
        if numbered:
            cur.items += [(chr(ord("a") + len(cur.items) + i), b) for i, b in enumerate(bullets)]
        else:
            cur.options = [(None, b) for b in bullets] + cur.options

    for p in paras:
        m = QSTART.match(p.text)
        if m and not p.bullet:
            close()
            bullets = []
            cur = Question(m.group(1) + m.group(2), m.group(3).strip())
            qs.setdefault(cur.number, cur)
            continue
        if cur is None or ROUTING.match(p.text):
            continue
        if p.bullet:
            bullets.append(p.text.strip())
        elif m := ITEM.match(p.text):
            cur.items.append((m.group(1), m.group(2).strip()))
        elif m := CODE.match(p.text):
            cur.options.append((int(m.group(1)), m.group(2).strip()))
    close()
    return qs


# --- Fills and model wording --------------------------------------------------------------

FILLS = {
    "GB": {"country": "Britain", "gov": "the British government", "poss": "Britain's", "fuel": "petrol"},
    "US": {"country": "the U.S.", "gov": "the U.S. government", "poss": "the U.S.'s", "fuel": "gas"},
    # model wording: the own-country fill is "this country" (Step 1.7). The U.S. named as a
    # country in its own right (Q12A, Q17, Q18, Q19B, Q25A, Q35, Q39, Q44, Q47, Q50) stays named:
    # for British respondents it is a foreign country, so it is never turned into "this country".
    "MODEL": {"country": "this country", "gov": "the government", "poss": "this country's", "fuel": "petrol"},
}
ROUTING_NOTE = re.compile(r"\s*\[(?:Ask|Not asked|Do not ask|ASK|NOT ASKED)[^\]]*\]")
INSERTS = [  # '(INSERT)' in a stem, where the item goes
    (r"the government of \(INSERT\)", "the government of each of the following"),
    (r"opinion of \(INSERT\)", "opinion of each of the following"),
    (r"dealing with\s*(?:…|\.\.\.)\s*\(INSERT\)", "dealing with each of the following"),
    (r"\s*\[INSERT ITEM\]\.?", ""),
]


def fill(text: str, country: str) -> str:
    """Master text with Pew's fills resolved for one country (GB, US) or for the model."""
    f = FILLS[country]
    t = ROUTING_NOTE.sub("", text)
    for pat, rep in INSERTS:
        t = re.sub(pat, rep, t)
    t = re.sub(r"\s*\(New\)", "", t)
    t = re.sub(r"\bthe \((?:S|s)urvey country\) government\b", f["gov"], t)
    t = re.sub(r"\((?:S|s)urvey country['’]s\)", f["poss"], t)
    t = re.sub(r"\((?:S|s)urvey country\)", f["country"], t)
    t = t.replace("<state or government>", "government")
    t = t.replace("[gas/petrol]", f["fuel"])
    t = re.sub(r"\[([^\]\n]+)\]", r"\1", t)  # '[ISIS]', '[cyberattacks]': words kept
    t = re.sub(r"\s+([?.,;:])", r"\1", re.sub(r"\s+", " ", t))
    return t.strip()


def fill_differences(text: str) -> list[str]:
    """Fills whose GB and US versions differ other than by the country's name ('[gas/petrol]')."""
    return ["GB 'petrol' / US 'gas'"] if "[gas/petrol]" in text else []


OUR = [  # Pew's own-country wording -> "this country" (Step 1.7)
    (r"\bour economic situation\b", "the economic situation"),
    (r"\bthat is our NATO ally\b", "that is a NATO ally of this country"),
    (r"\bour country\b", "this country"),
]
SPELLING = [  # British forms british() doesn't cover
    (r"\bneighboring\b", "neighbouring"),
    (r"\bdestabiliz(e|es|ed|ing)\b", r"destabilis\1"),
    (r"\bpublically\b", "publicly"),
    (r"\bpractice (their|your) religion\b", r"practise \1 religion"),
    (r"\bU\.S\.(?=,| [a-z])", "US"),
    (r"\b(replaced?) U\.S\.", r"\1 the US"),  # Q18 options, as in its stem ('replace the U.S.')
    (r"\bU\.S\.", "US"),
]
EMPHASIS = [  # interviewer emphasis in capitals ('which ONE', 'publicly OR that'); read-out cues
    (r"\bONE\b", "one"),
    (r"\s+OR\s*$", ""),  # 'Japan OR' (the last option follows when read out)
    (r"\bOR\b", "or"),
]


def model_wording(text: str) -> str:
    """Model wording of a stem, item or option (from the master text)."""
    t = strip_cues(fill(text, "MODEL"))
    for pat, rep in OUR + EMPHASIS:
        t = re.sub(pat, rep, t)
    t = british(t)
    for pat, rep in SPELLING:
        t = re.sub(pat, rep, t)
    return re.sub(r"\s+", " ", t).strip().rstrip(" ,")


# Pew lead-ins that refer back to an earlier question the model never sees (Step 1 "dead
# mode-cue cleanup", applied after strip_mode_phrasing). Judgement call.
PEW_MODE_RULES: list[tuple[str, str, str]] = [
    ("On another topic", r"^On another topic\s*(?:…|\.\.\.)\s*", ""),
    # Q30 and Q31 ask "do you think that …" but Pew prints a full stop (Dan, 8 Dec)
    ("question mark", r"^(For each of the following, do you think that .*)\.$", r"\1?"),
]


def model_stem(stem: str) -> str:
    out = strip_mode_phrasing(model_wording(stem))
    for _, pattern, repl in PEW_MODE_RULES:
        out = re.sub(pattern, repl, out)
    return out[:1].upper() + out[1:]


# --- Option codes -------------------------------------------------------------------------


def sav_labels(path: Path = SAV) -> tuple[dict[str, dict[int, str]], dict[str, str]]:
    """Value labels and variable labels of the Pew questions (metadata only)."""
    _, meta = pyreadstat.read_sav(path, metadataonly=True, user_missing=True)
    labels = {v: {int(c): l for c, l in meta.variable_value_labels.get(v, {}).items()} for v in QUESTIONS}
    return labels, {v: meta.column_names_to_labels.get(v) or "" for v in QUESTIONS}


def substantive_codes(labels: dict[int, str]) -> dict[int, str]:
    return {c: l for c, l in sorted(labels.items())
            if not looks_missing(l) and not VOLUNTEERED.search(split_label(l)[1])}


def _words(t: str) -> set[str]:
    t = t.lower().replace("’", "'").replace("–", "-").replace("publically", "publicly")
    return set(re.findall(r"[a-z0-9']+", t))


def bind_codes(var: str, options: list[tuple[int | None, str]], labels: dict[int, str]) -> list[int]:
    """The .sav code of each substantive option. Numbered options keep their printed number,
    which must be a substantive code; bulleted options take the substantive codes in order.
    Either way each option's words must overlap its own label's (Dice >= 0.5) more than any
    other substantive label's, or the run stops."""
    subs = substantive_codes(labels)
    if len(options) != len(subs):
        raise ValueError(f"{var}: {len(options)} printed options, {len(subs)} substantive codes {subs}")
    codes = [c if c is not None else list(subs)[i] for i, (c, _) in enumerate(options)]
    def dice(x: str, y: str) -> float:
        a, b = _words(x), _words(y)
        return 2 * len(a & b) / (len(a) + len(b))

    for code, (_, text) in zip(codes, options):
        if code not in subs:
            raise ValueError(f"{var}: printed code {code} is not a substantive code {subs}")
        own = dice(text, subs[code])
        best = max(subs, key=lambda c: dice(text, subs[c]))
        if own < 0.5 or (best != code and dice(text, subs[best]) >= own):
            raise ValueError(f"{var}: option {text!r} doesn't match code {code} {subs[code]!r} ({own:.2f})")
    return codes


NOMINAL = {"Q17", "Q43", "Q47", "Q18"}  # lists of 3+ options with no order


# --- Building the sheet -------------------------------------------------------------------


def var_parts(var: str) -> tuple[str, str | None]:
    m = re.fullmatch(r"Q(\d+)([A-Z]?)", var)
    return m.group(1), (m.group(2).lower() or None)


def build(limit: int | None = None, vars: list[str] | None = None) -> pd.DataFrame:
    """The wording sheet for `vars` (default: QUESTIONS), or the first `limit` of them."""
    qs = parse_questions(docx_paragraphs())
    labels, var_labels = sav_labels()
    rows = []
    for var in (vars if vars is not None else QUESTIONS)[:limit]:
        num, letter = var_parts(var)
        q = qs[num]
        item = ""
        if letter:
            found = dict(q.items)
            if letter not in found:
                raise ValueError(f"{var}: item {letter} not in questionnaire Q{num} {list(found)}")
            item = found[letter]
        opts = [(c, o) for c, o in q.options
                if not re.search(r"DO NOT READ|Volunteer", o, re.I)]
        codes = bind_codes(var, opts, labels[var])
        texts = {}
        for country in ("GB", "US"):
            texts[country] = (fill(q.stem, country), fill(item, country),
                              " | ".join(fill(o, country) for _, o in opts))
        master = " ".join([q.stem, item, *(o for _, o in opts)])
        diffs = fill_differences(master)
        stem = model_stem(q.stem)
        m_item = model_wording(item)
        m_item = m_item[:1].upper() + m_item[1:]
        m_opts = " | ".join(_label(model_wording(o)) for _, o in opts)
        m_opts = re.sub(r"\bNot Justified\b", "Not justified", m_opts)
        rows.append({
            "module": MODULE,
            "var": var,
            "question_no": f"Q{num}{letter or ''}",
            "battery_id": f"{MODULE}_Q{num}",
            "stem_gb": texts["GB"][0], "item_gb": texts["GB"][1], "options_gb": texts["GB"][2],
            "stem_us": texts["US"][0], "item_us": texts["US"][1], "options_us": texts["US"][2],
            "source_note": "Pew master questionnaire (one for all countries), fills resolved per country"
                           + ("; names the US (own country for US respondents, foreign for GB)"
                              if re.search(r"U\.S\.|United States|Obama", master) else "")
                           + f"; .sav label: {var_labels[var][:120]}",
            "differs_auto": bool(diffs),
            "differs_detail": "; ".join(diffs),
            "country_ref": model_country_ref(stem, m_item, m_opts),
            "country_ref_source": bool(re.search(r"survey country|our country|U\.S\.|United States", q.stem + item + " ".join(o for _, o in opts), re.I)),
            "model_stem": stem,
            "model_item": m_item,
            "model_options": m_opts,
            "option_codes": " | ".join(f"c{c}" for c in codes),
            "ordered": var not in NOMINAL,
            "option_count": len(codes),
            # the US, or its president, named as a country in its own right: the US
            # respondents' own country, a foreign one for the British (referent differs)
            "names_us": bool(re.search(r"U\.S\.|United States|Obama", master)),
        })
    return pd.DataFrame(rows, columns=COLUMNS)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limit", type=int, help="only the first N questions")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    out = args.out or (ROOT / "data" / "interim" / f"limit{args.limit}" / OUT.name if args.limit else OUT)
    out.parent.mkdir(parents=True, exist_ok=True)
    df = build(args.limit)
    df.to_csv(out, index=False)
    print(f"wrote {out}: {len(df)} questions, {df['battery_id'].nunique()} batteries; "
          f"differs_auto {int(df['differs_auto'].sum())}, country_ref {int(df['country_ref'].sum())}")
    return df


if __name__ == "__main__":
    main()
