"""TV1 owns this file: preparation and final selection."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Collection, Sequence
import re
import unicodedata

from contracts import (
    FIELDS,
    Address,
    Candidate,
    Catalog,
    EvaluatedPlan,
    Field,
    FieldPlan,
    Plan,
    Prepare,
    Select,
    rank_key,
)

DEFAULT_THRESHOLD = 0.40
MAX_PLANS = 10
MAX_ALIAS_CANDIDATES = 8

_VI_UPPER = (
    "A-ZĐ"
    "ÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬ"
    "ÈÉẺẼẸÊỀẾỂỄỆ"
    "ÌÍỈĨỊ"
    "ÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢ"
    "ÙÚỦŨỤƯỪỨỬỮỰ"
    "ỲÝỶỸỴ"
)

_DATE_THANG_RE = re.compile(r"^(\d+)\s+thang\s+(\d+)$")
_DATE_SLASH_RE = re.compile(r"^(\d+)/(\d+)$")
_DATE_STREET_START_RE = re.compile(
    r"^\d+\s+(?:th[aáàảãạăắằẳẵặâấầẩẫậ]ng\b|th[aáàảãạăắằẳẵặâấầẩẫậ]?n?g\s+\d+\b)",
    re.IGNORECASE,
)

_ALLEY_PREFIX_RE = re.compile(
    r"^(?:ngách|ngach|ngõ|ngo|hẻm|hem|kiệt|kiet)\s+(?:(?:số|so)\s+)?\d+[a-zA-Z]?(?:[/\-]\d+[a-zA-Z]?)*\s+",
    re.IGNORECASE,
)
_HOUSE_NUM_WITH_LETTER_PREFIX_RE = re.compile(
    r"^(?:(?:số\s+nhà|so\s+nha|sn\.?)\s+)?\d+[a-zA-Z]?(?:[/\-]\d+[a-zA-Z]?)*\s+[A-Za-z](?=\s+(?:đường|duong|phố|pho|ngõ|ngo|hẻm|hem|ngách|ngach|kiệt|kiet)\b)\s+",
    re.IGNORECASE,
)
_HOUSE_NUM_SLASH_LETTER_RE = re.compile(
    r"^(?:(?:số\s+nhà|so\s+nha|sn\.?)\s+)?\d+[a-zA-Z]?(?:/\d+[a-zA-Z]?)+(?:\s+[A-Za-z])?\s+",
    re.IGNORECASE,
)
_HOUSE_NUM_RE = re.compile(
    r"^(?:(?:số\s+nhà|so\s+nha|sn\.?)\s+)?\d+[a-zA-Z]?(?:[/\-]\d+[a-zA-Z]?)*\s+",
    re.IGNORECASE,
)
_SO_HOUSE_NUM_RE = re.compile(
    r"^(?:số|so)\s+\d+[a-zA-Z]?(?:[/\-]\d+[a-zA-Z]?)*\s+",
    re.IGNORECASE,
)
_STREET_WORD_PREFIX_RE = re.compile(r"^(?:đường|duong|phố|pho)\b\.?\s+", re.IGNORECASE)
_STREET_GLUED_PREFIX_RE = re.compile(rf"^(?:Đường|Duong|Phố|Pho)(?=[{_VI_UPPER}0-9])")
_STREET_DOT_PREFIX_RE = re.compile(r"^[ĐđDd]\.\s*")

_WARD_ACCENTED_PREFIX_RE = re.compile(r"^(?:phường|xã|thị\s+trấn|đặc\s+khu)\b\.?\s+", re.IGNORECASE)
_WARD_GLUED_ACCENTED_RE = re.compile(rf"^(?:Phường|Xã|Thị\s+trấn|Đặc\s+khu)(?=[{_VI_UPPER}0-9])")
_WARD_UNACCENTED_PREFIX_RE = re.compile(r"^(?:phuong|xa|thi\s+tran|dac\s+khu)\b\.?\s+", re.IGNORECASE)
_WARD_ABBR_PREFIX_RE = re.compile(r"^(?:(?:p|x|tt)\.\s*|(?:p|x|tt)\s+)", re.IGNORECASE)
_WARD_GLUED_UPPER_RE = re.compile(rf"^(?:P|X|TT)(?=[{_VI_UPPER}0-9])")
_WARD_GLUED_LOWER_RE = re.compile(r"^(?:phuong|xa|p|x)(?=[a-z0-9])", re.IGNORECASE)

_PROVINCE_ACCENTED_PREFIX_RE = re.compile(r"^(?:thành\s+phố|tỉnh)\b\.?\s+", re.IGNORECASE)
_PROVINCE_GLUED_ACCENTED_RE = re.compile(rf"^(?:Thành\s+phố|Thanh\s+pho|Tỉnh|Tinh)(?=[{_VI_UPPER}0-9])")
_PROVINCE_UNACCENTED_PREFIX_RE = re.compile(r"^(?:thanh\s+pho|tinh)\b\.?\s+", re.IGNORECASE)
_PROVINCE_ABBR_PREFIX_RE = re.compile(r"^(?:(?:tp|t)\.\s*|(?:tp|t)\s+)", re.IGNORECASE)
_PROVINCE_GLUED_UPPER_RE = re.compile(rf"^(?:TP|T)(?=[{_VI_UPPER}])")
_PROVINCE_GLUED_LOWER_RE = re.compile(r"^(?:thanh\s*pho|tinh|tp|t)(?=[a-z0-9])", re.IGNORECASE)

_DISTRICT_SEGMENT_RE = re.compile(
    r"^(?:quận|quan|huyện|huyen|thị\s+xã|thi\s+xa|q\.\s*|q\s+|q(?=\d)|h\.\s*|h\s+|tx\.\s*|tx\s+)",
    re.IGNORECASE,
)
_COUNTRY_SEGMENT_RE = re.compile(r"^(?:việt\s*nam|viet\s*nam|vn)$", re.IGNORECASE)

_INTERNAL_PROVINCE_CI_RE = re.compile(
    r"\s+(?=(?:thành\s+phố|thanh\s+pho|tỉnh|tinh)\s+\S"
    r"|(?:tp|t)\.\s*\S"
    r"|tp\s+\S)",
    re.IGNORECASE,
)
_INTERNAL_PROVINCE_CS_RE = re.compile(
    rf"\s+(?=(?:Thành\s+phố|Thanh\s+pho|Tỉnh|Tinh|TP|T)(?=[{_VI_UPPER}])"
    rf"|T\s+[{_VI_UPPER}])"
)
_INTERNAL_DISTRICT_CI_RE = re.compile(
    r"\s+(?=(?:quận|quan|huyện|huyen|thị\s+xã|thi\s+xa)\s+\S"
    r"|(?:q|h|tx)\.\s*\S)",
    re.IGNORECASE,
)
_INTERNAL_DISTRICT_CS_RE = re.compile(rf"\s+(?=(?:Quận|Huyện|Thị\s+xã|Q)(?=[{_VI_UPPER}0-9]))")
_INTERNAL_WARD_CI_RE = re.compile(
    r"\s+(?=(?:phường|xã|thị\s+trấn|đặc\s+khu|phuong|xa|thi\s+tran|dac\s+khu)\s+\S"
    r"|(?:p|x|tt)\.\s*\S)",
    re.IGNORECASE,
)
_INTERNAL_WARD_CS_RE = re.compile(
    rf"\s+(?=(?:Phường|Xã|Thị\s+trấn|Đặc\s+khu|P|X|TT)(?=[{_VI_UPPER}0-9])"
    rf"|(?:P|X|TT)\s+[{_VI_UPPER}0-9])"
)
_TONE_NORMALIZE_RULES = (
    ("òa", "oà"), ("óa", "oá"), ("ỏa", "oả"), ("õa", "oã"), ("ọa", "oạ"),
    ("òe", "oè"), ("óe", "oé"), ("ỏe", "oẻ"), ("õe", "oẽ"), ("ọe", "oẹ"),
    ("ùy", "uỳ"), ("úy", "uý"), ("ủy", "uỷ"), ("ũy", "uỹ"), ("ụy", "uỵ"),
)


def normalize(text: str) -> str:
    folded = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9/]+", " ", folded).split())


def normalize_accented(text: str) -> str:
    cleaned = unicodedata.normalize("NFC", text).casefold()
    cleaned = re.sub(r"[^\w/]+", " ", cleaned)
    cleaned = cleaned.replace("_", " ")
    return " ".join(cleaned.split())


def _canonical_tone(text: str) -> str:
    result = normalize_accented(text)
    for src, dst in _TONE_NORMALIZE_RULES:
        result = result.replace(src, dst)
    return result


def compact(text: str) -> str:
    return re.sub(r"[^a-z0-9/]+", "", normalize(text))


def _token_abbr(token: str) -> str:
    return token if token.isdigit() else token[0]


def generate_abbreviations(text: str) -> set[str]:
    norm = normalize(text)
    if not norm:
        return set()
    aliases: set[str] = set()
    m = _DATE_THANG_RE.match(norm)
    if m:
        aliases.add(f"{m.group(1)}/{m.group(2)}")
    m = _DATE_SLASH_RE.match(norm)
    if m:
        aliases.add(f"{m.group(1)}thang{m.group(2)}")

    tokens = norm.split()
    if len(tokens) < 2:
        return aliases

    initials = "".join(_token_abbr(t) for t in tokens)
    aliases.add(initials)

    if len(tokens) <= 6:
        for i in range(1, len(tokens)):
            aliases.add("".join(_token_abbr(t) for t in tokens[:i]) + "".join(tokens[i:]))

    if len(tokens) == 3:
        aliases.add(tokens[0] + _token_abbr(tokens[1]) + tokens[2])
        aliases.add(tokens[0] + _token_abbr(tokens[1]) + _token_abbr(tokens[2]))

    aliases.discard(compact(norm))
    return aliases


def _generate_spaced_abbreviations(text: str) -> tuple[str, ...]:
    norm = normalize(text)
    tokens = norm.split()
    if len(tokens) < 2:
        return ()
    variants: list[str] = []
    variants.append(" ".join(_token_abbr(t) for t in tokens))
    if len(tokens) <= 5:
        for i in range(1, len(tokens)):
            variants.append(" ".join([*(_token_abbr(t) for t in tokens[:i]), *tokens[i:]]))
    return tuple(dict.fromkeys(v for v in variants if v != norm))


def _alias_bigrams(text: str) -> set[str]:
    padded = f" {text} "
    return {padded[i:i + 2] for i in range(len(padded) - 1)}


def remove_house_number(text: str, known_streets: Collection[str] = frozenset()) -> str:
    current = unicodedata.normalize("NFC", text).strip(" ,;.-")
    while current:
        norm = normalize(current)
        if norm in known_streets or normalize_accented(current) in known_streets:
            break

        next_text = current
        m = _ALLEY_PREFIX_RE.match(current)
        if m:
            candidate = current[m.end():].strip()
            if candidate:
                next_text = candidate
        elif _HOUSE_NUM_WITH_LETTER_PREFIX_RE.match(current):
            m = _HOUSE_NUM_WITH_LETTER_PREFIX_RE.match(current)
            candidate = current[m.end():].strip()
            if candidate:
                next_text = candidate
        elif not _DATE_STREET_START_RE.match(current) and _HOUSE_NUM_RE.match(current):
            m_slash = _HOUSE_NUM_SLASH_LETTER_RE.match(current)
            m_num = _HOUSE_NUM_RE.match(current)
            if m_slash and m_slash.end() > m_num.end():
                cand_with_letter = current[m_slash.end():].strip()
                if cand_with_letter and (
                    normalize(cand_with_letter) in known_streets
                    or normalize_accented(cand_with_letter) in known_streets
                ):
                    next_text = cand_with_letter
                else:
                    cand = current[m_num.end():].strip()
                    if cand:
                        next_text = cand
            else:
                cand = current[m_num.end():].strip()
                if cand:
                    next_text = cand
        elif _SO_HOUSE_NUM_RE.match(current):
            m = _SO_HOUSE_NUM_RE.match(current)
            matched_so = current[:m.end()].strip()
            candidate = current[m.end():].strip()
            if (
                candidate
                and normalize(matched_so) not in known_streets
                and normalize_accented(matched_so) not in known_streets
            ):
                next_text = candidate
        elif _STREET_WORD_PREFIX_RE.match(current):
            m = _STREET_WORD_PREFIX_RE.match(current)
            candidate = current[m.end():].strip()
            if candidate:
                next_text = candidate
        elif _STREET_GLUED_PREFIX_RE.match(current):
            m = _STREET_GLUED_PREFIX_RE.match(current)
            candidate = current[m.end():].strip()
            if candidate:
                next_text = candidate
        elif _STREET_DOT_PREFIX_RE.match(current):
            m = _STREET_DOT_PREFIX_RE.match(current)
            candidate = current[m.end():].strip()
            if candidate:
                next_text = candidate

        if next_text == current:
            break
        current = next_text
    return current


def _looks_like_abbreviation(raw: str, norm: str) -> bool:
    stripped = raw.strip()
    if "." in stripped and len(norm) <= 16:
        return True
    tokens = norm.split()
    if any(len(t) == 1 and t.isalpha() for t in tokens):
        return True
    letters = [c for c in stripped if c.isalpha()]
    if len(letters) >= 2 and all(c.isupper() for c in letters) and len(letters) <= 8:
        return True
    return False


class AddressPreprocessor:
    def __init__(self, catalog: Catalog, threshold: float = DEFAULT_THRESHOLD):
        self.threshold = threshold
        self.catalog: dict[Field, tuple[str, ...]] = {
            field: tuple(dict.fromkeys(catalog.get(field, ()))) for field in FIELDS
        }
        self.norm_of: dict[Field, dict[str, str]] = {field: {} for field in FIELDS}
        self.accented_map: dict[Field, dict[str, tuple[str, ...]]] = {field: {} for field in FIELDS}
        self.tone_map: dict[Field, dict[str, tuple[str, ...]]] = {field: {} for field in FIELDS}
        self.unaccented_map: dict[Field, dict[str, tuple[str, ...]]] = {field: {} for field in FIELDS}
        self.compact_map: dict[Field, dict[str, tuple[str, ...]]] = {field: {} for field in FIELDS}
        self.alias_map: dict[Field, dict[str, tuple[str, ...]]] = {field: {} for field in FIELDS}
        self.alias_variants: dict[Field, dict[str, tuple[str, ...]]] = {field: {} for field in FIELDS}
        self._alias_postings: dict[Field, dict[str, list[tuple[str, str]]]] = {
            field: defaultdict(list) for field in FIELDS
        }
        self.max_tokens: dict[Field, int] = {"street": 6, "ward": 4, "province": 4}

        for field in FIELDS:
            acc_buckets: dict[str, list[str]] = defaultdict(list)
            tone_buckets: dict[str, list[str]] = defaultdict(list)
            unacc_buckets: dict[str, list[str]] = defaultdict(list)
            comp_buckets: dict[str, list[str]] = defaultdict(list)
            alias_buckets: dict[str, list[str]] = defaultdict(list)
            max_tok = 1

            for name in self.catalog[field]:
                norm = normalize(name)
                if not norm:
                    continue
                self.norm_of[field][name] = norm
                tok_count = len(norm.split())
                if tok_count > max_tok:
                    max_tok = tok_count

                acc_buckets[normalize_accented(name)].append(name)
                tone_buckets[_canonical_tone(name)].append(name)
                unacc_buckets[norm].append(name)
                comp = compact(norm)
                if comp:
                    comp_buckets[comp].append(name)

                abbrs = generate_abbreviations(norm)
                spaced = _generate_spaced_abbreviations(norm)
                for alias in abbrs:
                    alias_buckets[alias].append(name)

                useful_variants = tuple(
                    dict.fromkeys(
                        v for v in (*sorted(abbrs), *spaced)
                        if len(v.replace(" ", "")) >= 3 and v != norm
                    )
                )
                self.alias_variants[field][name] = useful_variants

                indexed_keys: set[str] = set()
                for v in useful_variants:
                    key = compact(v)
                    if len(key) >= 3 and key not in indexed_keys:
                        indexed_keys.add(key)
                        for bg in _alias_bigrams(key):
                            self._alias_postings[field][bg].append((key, name))

            self.accented_map[field] = {k: tuple(v) for k, v in acc_buckets.items()}
            self.tone_map[field] = {k: tuple(v) for k, v in tone_buckets.items()}
            self.unaccented_map[field] = {k: tuple(v) for k, v in unacc_buckets.items()}
            self.compact_map[field] = {k: tuple(v) for k, v in comp_buckets.items()}
            self.alias_map[field] = {k: tuple(v) for k, v in alias_buckets.items()}
            cap = 4 if field != "street" else 8
            self.max_tokens[field] = min(max_tok, cap)

        self._known_streets = set(self.unaccented_map["street"]) | set(self.accented_map["street"])

    def _has_direct_match(self, text: str, field: Field) -> bool:
        if not text:
            return False
        if normalize_accented(text) in self.accented_map[field]:
            return True
        norm = normalize(text)
        if norm in self.unaccented_map[field]:
            return True
        comp = compact(norm)
        return comp in self.compact_map[field]

    def _has_direct_or_alias_match(self, text: str, field: Field) -> bool:
        if self._has_direct_match(text, field):
            return True
        comp = compact(text)
        return comp in self.alias_map[field]

    def _strip_ward_prefix(self, raw: str) -> tuple[str, bool]:
        current = unicodedata.normalize("NFC", raw).strip(" ,;-")
        if not current or self._has_direct_match(current, "ward"):
            return current, False

        for pattern in (_WARD_ACCENTED_PREFIX_RE, _WARD_GLUED_ACCENTED_RE, _WARD_ABBR_PREFIX_RE, _WARD_GLUED_UPPER_RE):
            m = pattern.match(current)
            if m:
                rest = current[m.end():].strip(" ,;-")
                if rest:
                    return rest, True

        m = _WARD_UNACCENTED_PREFIX_RE.match(current)
        if m:
            first_word = current[:m.end()].strip().casefold()
            if first_word == normalize(first_word):
                rest = current[m.end():].strip(" ,;-")
                if rest:
                    return rest, True

        m = _WARD_GLUED_LOWER_RE.match(current)
        if m:
            rest = current[m.end():].strip(" ,;-")
            if rest and self._has_direct_or_alias_match(rest, "ward"):
                return rest, True

        return current, False

    def _strip_province_prefix(self, raw: str) -> tuple[str, bool]:
        current = unicodedata.normalize("NFC", raw).strip(" ,;-")
        if not current or self._has_direct_match(current, "province"):
            return current, False

        for pattern in (
            _PROVINCE_ACCENTED_PREFIX_RE,
            _PROVINCE_GLUED_ACCENTED_RE,
            _PROVINCE_ABBR_PREFIX_RE,
            _PROVINCE_GLUED_UPPER_RE,
        ):
            m = pattern.match(current)
            if m:
                rest = current[m.end():].strip(" ,;-")
                if rest:
                    return rest, True

        m = _PROVINCE_UNACCENTED_PREFIX_RE.match(current)
        if m:
            prefix_text = current[:m.end()].strip().casefold()
            if prefix_text == normalize(prefix_text):
                rest = current[m.end():].strip(" ,;-")
                if rest:
                    return rest, True

        m = _PROVINCE_GLUED_LOWER_RE.match(current)
        if m:
            rest = current[m.end():].strip(" ,;-")
            if rest and self._has_direct_or_alias_match(rest, "province"):
                return rest, True

        return current, False

    def strip_field_prefix(self, raw: str, field: Field) -> tuple[str, bool]:
        if field == "street":
            cleaned = remove_house_number(raw, self._known_streets)
            return cleaned, cleaned != unicodedata.normalize("NFC", raw).strip(" ,;.-")
        if field == "ward":
            return self._strip_ward_prefix(raw)
        return self._strip_province_prefix(raw)

    def _is_district_segment(self, raw: str) -> bool:
        text = unicodedata.normalize("NFC", raw).strip()
        if not text or not _DISTRICT_SEGMENT_RE.match(text):
            return False
        return not any(self._has_direct_or_alias_match(text, field) for field in FIELDS)

    def exact_match(self, text: str, field: Field) -> list[str]:
        if not text or not text.strip():
            return []
        acc = normalize_accented(text)
        if acc in self.accented_map[field]:
            return list(self.accented_map[field][acc])
        tone = _canonical_tone(text)
        if tone in self.tone_map[field]:
            return list(self.tone_map[field][tone])
        norm = normalize(text)
        if norm in self.unaccented_map[field]:
            return list(self.unaccented_map[field][norm])
        comp = compact(norm)
        if comp in self.compact_map[field]:
            return list(self.compact_map[field][comp])
        return []

    def abbreviation_match(self, text: str, field: Field) -> list[str]:
        if not text or not text.strip():
            return []
        norm = normalize(text)
        if not norm:
            return []
        comp = compact(norm)
        matches = self.alias_map[field].get(comp)
        if matches:
            return list(matches)
        reverse: list[str] = []
        for abbr in generate_abbreviations(norm):
            for name in self.compact_map[field].get(abbr, ()):
                if name not in reverse:
                    reverse.append(name)
        return reverse

    def _alias_extra_candidates(self, raw: str, norm: str, field: Field) -> tuple[Candidate, ...]:
        comp = compact(norm)
        if len(comp) < 2:
            return ()
        should_search = _looks_like_abbreviation(raw, norm) or (
            field == "province" and len(comp) <= 7 and " " not in norm
        )
        if not should_search:
            return ()

        q_grams = _alias_bigrams(comp)
        scores: dict[str, tuple[float, str]] = {}
        counts: dict[tuple[str, str], int] = defaultdict(int)
        for bg in q_grams:
            for alias_key, name in self._alias_postings[field].get(bg, ()):
                if abs(len(alias_key) - len(comp)) <= 2:
                    counts[(alias_key, name)] += 1

        for (alias_key, name), shared in counts.items():
            a_grams = _alias_bigrams(alias_key)
            dice = 2 * shared / (len(q_grams) + len(a_grams))
            prev = scores.get(name)
            if prev is None or dice > prev[0]:
                scores[name] = (dice, alias_key)

        if field == "province" and len(comp) <= 5 and not scores:
            q_chars = set(comp)
            for name, variants in self.alias_variants[field].items():
                for v in variants:
                    vc = compact(v)
                    if abs(len(vc) - len(comp)) <= 1 and len(q_chars & set(vc)) >= min(2, len(comp)):
                        scores[name] = (0.1, vc)
                        break

        top = sorted(scores.items(), key=lambda item: (-item[1][0], item[0]))[:MAX_ALIAS_CANDIDATES]
        return tuple(
            Candidate(
                name=name,
                variant=self.norm_of[field][name],
                retrieval_score=0.0,
                variants=self.alias_variants[field].get(name, ()),
            )
            for name, _ in top
        )

    def _build_field_plan(self, raw: str, field: Field) -> FieldPlan:
        if not raw or not raw.strip():
            return FieldPlan("missing")
        if field == "ward" and self._is_district_segment(raw):
            return FieldPlan("missing")
        cleaned, _ = self.strip_field_prefix(raw, field)
        norm = normalize(cleaned)
        if not norm:
            return FieldPlan("missing")

        exact = self.exact_match(cleaned, field)
        if len(exact) == 1:
            return FieldPlan("resolved", query=norm, name=exact[0])
        if len(exact) > 1:
            extras = tuple(Candidate(name, self.norm_of[field][name], 0.0) for name in exact)
            return FieldPlan("unresolved", query=norm, extra_candidates=extras)

        abbr = self.abbreviation_match(cleaned, field)
        if abbr:
            comp = compact(norm)
            is_weak_short = (
                field != "province"
                and len(comp) == 2
                and comp.isalpha()
                and cleaned.islower()
                and " " not in cleaned
                and "." not in cleaned
            )
            if len(abbr) == 1 and not is_weak_short:
                return FieldPlan("resolved", query=norm, name=abbr[0])
            extras = tuple(
                Candidate(
                    name,
                    self.norm_of[field][name],
                    0.0,
                    tuple(dict.fromkeys((norm, comp, *self.alias_variants[field].get(name, ())))),
                )
                for name in abbr
            )
            return FieldPlan("unresolved", query=norm, extra_candidates=extras)

        extras = self._alias_extra_candidates(cleaned, norm, field)
        return FieldPlan("unresolved", query=norm, extra_candidates=extras)

    def _strong_match_kind(self, raw: str, field: Field) -> int:
        if not raw.strip():
            return 0
        cleaned, had_prefix = self.strip_field_prefix(raw, field)
        if not cleaned:
            return 0
        exact = self.exact_match(cleaned, field)
        if len(exact) == 1:
            return 3 if had_prefix else 2
        if len(exact) > 1:
            return 1
        abbr = self.abbreviation_match(cleaned, field)
        if len(abbr) == 1:
            comp = compact(cleaned)
            if field != "province" and len(comp) == 2 and cleaned.islower() and "." not in cleaned and " " not in cleaned:
                return 0
            return 2 if had_prefix else 1
        return 0

    def _find_internal_boundary(self, text: str, patterns: Sequence[re.Pattern[str]], *, rightmost: bool = True) -> int | None:
        positions: list[int] = []
        for pattern in patterns:
            for match in pattern.finditer(text):
                if match.start() > 0:
                    positions.append(match.start())
        if not positions:
            return None
        return max(positions) if rightmost else min(positions)

    def _split_by_internal_prefixes(self, text: str) -> tuple[str, str, str] | None:
        work = text.strip()
        province = ""
        ward = ""

        prov_pos = self._find_internal_boundary(work, (_INTERNAL_PROVINCE_CI_RE, _INTERNAL_PROVINCE_CS_RE), rightmost=True)
        if prov_pos is not None:
            cand_prov = work[prov_pos:].strip()
            cleaned_p, had_p = self._strip_province_prefix(cand_prov)
            if had_p and cleaned_p:
                province = cand_prov
                work = work[:prov_pos].strip()

        if province:
            dist_pos = self._find_internal_boundary(work, (_INTERNAL_DISTRICT_CI_RE, _INTERNAL_DISTRICT_CS_RE), rightmost=True)
            if dist_pos is not None:
                cand_dist = work[dist_pos:].strip()
                if self._is_district_segment(cand_dist):
                    work = work[:dist_pos].strip()

        ward_pos = self._find_internal_boundary(work, (_INTERNAL_WARD_CI_RE, _INTERNAL_WARD_CS_RE), rightmost=True)
        if ward_pos is not None:
            cand_ward = work[ward_pos:].strip()
            cleaned_w, had_w = self._strip_ward_prefix(cand_ward)
            if had_w and cleaned_w:
                ward = cand_ward
                work = work[:ward_pos].strip()

        if not province and not ward:
            return None
        return work, ward, province

    def _peel_right_exact(self, tokens: list[str], field: Field) -> tuple[int, int] | None:
        n = len(tokens)
        best: tuple[int, int] | None = None
        max_len = min(n, self.max_tokens[field])
        for length in range(max_len, 0, -1):
            span = " ".join(tokens[n - length:])
            strength = self._strong_match_kind(span, field)
            if strength > 0:
                if best is None or (strength, length) > (best[1], best[0]):
                    best = (length, strength)
                    if strength >= 2:
                        break
        return best

    def _peel_left_exact(self, tokens: list[str], field: Field) -> tuple[int, int] | None:
        n = len(tokens)
        best: tuple[int, int] | None = None
        max_len = min(n, self.max_tokens[field])
        for length in range(max_len, 0, -1):
            span = " ".join(tokens[:length])
            strength = self._strong_match_kind(span, field)
            if strength > 0:
                if best is None or (strength, length) > (best[1], best[0]):
                    best = (length, strength)
                    if strength >= 2:
                        break
        return best

    def _segment_two_fields_unmarked(self, text: str, left_field: Field, right_field: Field) -> list[tuple[str, str]]:
        stripped = remove_house_number(text, self._known_streets) if left_field == "street" else text.strip()
        tokens = stripped.split()
        if not tokens:
            return [("", "")]
        if len(tokens) == 1:
            l_match = self._strong_match_kind(stripped, left_field)
            r_match = self._strong_match_kind(stripped, right_field)
            if l_match > r_match:
                return [(stripped, "")]
            if r_match > l_match:
                return [("", stripped)]
            return [(stripped, ""), ("", stripped)]

        right_hit = self._peel_right_exact(tokens, right_field)
        if right_hit is not None:
            r_len, _ = right_hit
            left_span = " ".join(tokens[:-r_len])
            right_span = " ".join(tokens[-r_len:])
            if left_span and self._strong_match_kind(left_span, left_field) > 0:
                return [(left_span, right_span)]
            if not left_span:
                return [("", right_span)]
            return [(left_span, right_span), (stripped, "")]

        left_hit = self._peel_left_exact(tokens, left_field)
        if left_hit is not None:
            l_len, _ = left_hit
            left_span = " ".join(tokens[:l_len])
            right_span = " ".join(tokens[l_len:])
            if not right_span:
                return [(left_span, "")]
            return [(left_span, right_span), (stripped, "")]

        splits: list[tuple[str, str]] = []
        max_r = min(len(tokens), self.max_tokens[right_field])
        for r_len in range(0, max_r + 1):
            l_span = " ".join(tokens[:len(tokens) - r_len])
            r_span = " ".join(tokens[len(tokens) - r_len:])
            splits.append((l_span, r_span))
        return splits[:MAX_PLANS]

    def _segment_unmarked(self, text: str) -> list[dict[Field, str]]:
        raw = unicodedata.normalize("NFC", text).strip()
        if not raw:
            return [{"street": "", "ward": "", "province": ""}]

        if self._strong_match_kind(raw, "province") >= 2:
            return [{"street": "", "ward": "", "province": raw}]
        if self._strong_match_kind(raw, "ward") >= 2:
            return [{"street": "", "ward": raw, "province": ""}]
        if self._strong_match_kind(raw, "street") >= 2:
            return [{"street": raw, "ward": "", "province": ""}]

        stripped = remove_house_number(raw, self._known_streets)
        tokens = stripped.split()
        if not tokens:
            return [{"street": "", "ward": "", "province": ""}]

        if len(tokens) == 1:
            tok = tokens[0]
            scored = [(self._strong_match_kind(tok, f), f) for f in FIELDS]
            best_strength = max(s for s, _ in scored)
            if best_strength > 0:
                winners = [f for s, f in scored if s == best_strength]
                return [{fld: (tok if fld == w else "") for fld in FIELDS} for w in winners]
            return [
                {"street": tok, "ward": "", "province": ""},
                {"street": "", "ward": "", "province": tok},
                {"street": "", "ward": tok, "province": ""},
            ]

        n = len(tokens)
        prov_hit = self._peel_right_exact(tokens, "province")
        if prov_hit is not None:
            p_len, _ = prov_hit
            prov_span = " ".join(tokens[n - p_len:])
            rest_tokens = tokens[:n - p_len]
            if not rest_tokens:
                return [{"street": "", "ward": "", "province": prov_span}]
            rest_text = " ".join(rest_tokens)

            if self._strong_match_kind(rest_text, "street") > 0 and self._strong_match_kind(rest_text, "ward") == 0:
                return [{"street": rest_text, "ward": "", "province": prov_span}]
            if self._strong_match_kind(rest_text, "ward") > 0 and self._strong_match_kind(rest_text, "street") == 0:
                return [{"street": "", "ward": rest_text, "province": prov_span}]

            ward_hit = self._peel_right_exact(rest_tokens, "ward")
            if ward_hit is not None:
                w_len, _ = ward_hit
                ward_span = " ".join(rest_tokens[len(rest_tokens) - w_len:])
                street_span = " ".join(rest_tokens[:len(rest_tokens) - w_len])
                if not street_span or self._strong_match_kind(street_span, "street") > 0:
                    return [{"street": street_span, "ward": ward_span, "province": prov_span}]
                plans = [
                    {"street": street_span, "ward": ward_span, "province": prov_span},
                    {"street": rest_text, "ward": "", "province": prov_span},
                ]
                return plans

            street_hit = self._peel_left_exact(rest_tokens, "street")
            if street_hit is not None:
                s_len, _ = street_hit
                street_span = " ".join(rest_tokens[:s_len])
                ward_span = " ".join(rest_tokens[s_len:])
                return [
                    {"street": street_span, "ward": ward_span, "province": prov_span},
                    {"street": rest_text, "ward": "", "province": prov_span},
                ]

            plans: list[dict[Field, str]] = [
                {"street": rest_text, "ward": "", "province": prov_span},
                {"street": "", "ward": rest_text, "province": prov_span},
            ]
            max_w = min(len(rest_tokens) - 1, self.max_tokens["ward"])
            for w_len in range(1, max_w + 1):
                s_span = " ".join(rest_tokens[:len(rest_tokens) - w_len])
                w_span = " ".join(rest_tokens[len(rest_tokens) - w_len:])
                plans.append({"street": s_span, "ward": w_span, "province": prov_span})
            return plans[:MAX_PLANS]

        candidates: list[tuple[int, dict[Field, str]]] = []
        seen: set[tuple[str, str, str]] = set()

        def add_candidate(s: str, w: str, p: str, priority: int) -> None:
            key = (s, w, p)
            if key not in seen:
                seen.add(key)
                candidates.append((priority, {"street": s, "ward": w, "province": p}))

        street_hit = self._peel_left_exact(tokens, "street")
        if street_hit is not None:
            s_len, s_str = street_hit
            s_span = " ".join(tokens[:s_len])
            tail = tokens[s_len:]
            if not tail:
                add_candidate(s_span, "", "", 100 + s_str * 10)
            else:
                max_p = min(len(tail), self.max_tokens["province"])
                for p_len in range(1, max_p + 1):
                    w_span = " ".join(tail[:len(tail) - p_len])
                    p_span = " ".join(tail[len(tail) - p_len:])
                    bonus = 50 + s_str * 10
                    if w_span and self._strong_match_kind(w_span, "ward") > 0:
                        bonus += 30
                    if _looks_like_abbreviation(p_span, normalize(p_span)) and p_len == 1:
                        bonus += 15
                    add_candidate(s_span, w_span, p_span, bonus)
                add_candidate(s_span, " ".join(tail), "", 40 + s_str * 10)

        max_p = min(n, self.max_tokens["province"])
        max_w = min(n, self.max_tokens["ward"])
        for p_len in range(1, max_p + 1):
            p_span = " ".join(tokens[n - p_len:])
            rem = n - p_len
            p_bonus = 10 if (_looks_like_abbreviation(p_span, normalize(p_span)) and p_len == 1) else 0
            if rem > 0:
                add_candidate(" ".join(tokens[:rem]), "", p_span, 20 + p_bonus)
            for w_len in range(1, min(rem, max_w) + 1):
                s_span = " ".join(tokens[:rem - w_len])
                w_span = " ".join(tokens[rem - w_len:rem])
                w_bonus = 25 if self._strong_match_kind(w_span, "ward") > 0 else 0
                s_bonus = 25 if (s_span and self._strong_match_kind(s_span, "street") > 0) else 0
                prio = 25 + p_bonus + w_bonus + s_bonus - abs(p_len - 2)
                add_candidate(s_span, w_span, p_span, prio)

        add_candidate(stripped, "", "", 5)
        candidates.sort(key=lambda item: -item[0])
        return [plan for _, plan in candidates[:MAX_PLANS]]

    def _segment_comma_parts(self, raw_parts: list[str]) -> list[dict[Field, str]]:
        parts = [p.strip() for p in raw_parts]
        while len(parts) > 1 and _COUNTRY_SEGMENT_RE.match(parts[-1]):
            parts.pop()

        if len(parts) <= 3:
            parts = [part for part in parts if not self._is_district_segment(part)]

        if len(parts) == 3:
            p0, p1, p2 = parts
            return [{"street": p0, "ward": p1, "province": p2}]

        non_empty = [p for p in parts if p]
        if len(non_empty) > 3:
            filtered = [p for p in non_empty if not self._is_district_segment(p)]
            if len(filtered) == 3:
                return [{"street": filtered[0], "ward": filtered[1], "province": filtered[2]}]
            if len(filtered) == 2:
                return self._segment_two_comma_parts(filtered[0], filtered[1])
            if len(filtered) > 3:
                plans = [{"street": filtered[-3], "ward": filtered[-2], "province": filtered[-1]}]
                if filtered[0] != filtered[-3]:
                    plans.append({"street": filtered[0], "ward": filtered[-2], "province": filtered[-1]})
                return plans
            if len(filtered) == 1:
                return self._segment_no_comma(filtered[0])

        if len(non_empty) == 2:
            return self._segment_two_comma_parts(non_empty[0], non_empty[1])
        if len(non_empty) == 1:
            return self._segment_no_comma(non_empty[0])
        return [{"street": "", "ward": "", "province": ""}]

    def _segment_two_comma_parts(self, p0: str, p1: str) -> list[dict[Field, str]]:
        split0 = self._split_by_internal_prefixes(p0)
        if split0 is not None and split0[1] and not split0[2]:
            return [{"street": split0[0], "ward": split0[1], "province": p1}]
        split1 = self._split_by_internal_prefixes(p1)
        if split1 is not None and split1[2]:
            left_ward = split1[0] or split1[1]
            if left_ward:
                return [{"street": p0, "ward": left_ward, "province": split1[2]}]

        _, p0_has_w = self._strip_ward_prefix(p0)
        _, p1_has_w = self._strip_ward_prefix(p1)
        _, p1_has_p = self._strip_province_prefix(p1)

        if p0_has_w and p1_has_p:
            return [{"street": "", "ward": p0, "province": p1}]
        if p1_has_w and not p1_has_p:
            return [{"street": p0, "ward": p1, "province": ""}]

        s0 = self._strong_match_kind(p0, "street")
        w0 = self._strong_match_kind(p0, "ward")
        w1 = self._strong_match_kind(p1, "ward")
        pr1 = self._strong_match_kind(p1, "province")

        if s0 > 0 and pr1 > 0 and w0 == 0 and w1 == 0:
            return [{"street": p0, "ward": "", "province": p1}]
        if w0 > 0 and pr1 > 0 and s0 == 0:
            return [{"street": "", "ward": p0, "province": p1}]
        if s0 > 0 and w1 > 0 and pr1 == 0:
            return [{"street": p0, "ward": p1, "province": ""}]

        plans: list[dict[Field, str]] = [
            {"street": p0, "ward": "", "province": p1},
            {"street": p0, "ward": p1, "province": ""},
            {"street": "", "ward": p0, "province": p1},
        ]
        if pr1 > 0 and len(p0.split()) >= 3 and s0 == 0:
            for s_part, w_part in self._segment_two_fields_unmarked(p0, "street", "ward"):
                if s_part and w_part:
                    plans.append({"street": s_part, "ward": w_part, "province": p1})
        return plans[:MAX_PLANS]

    def _segment_no_comma(self, text: str) -> list[dict[Field, str]]:
        prefixed = self._split_by_internal_prefixes(text)
        if prefixed is not None:
            street_part, ward_part, prov_part = prefixed
            if ward_part and not prov_part:
                w_clean, _ = self._strip_ward_prefix(ward_part)
                if self._strong_match_kind(w_clean, "ward") > 0:
                    return [{"street": street_part, "ward": ward_part, "province": ""}]
                splits = self._segment_two_fields_unmarked(w_clean, "ward", "province")
                return [
                    {"street": street_part, "ward": w, "province": p}
                    for w, p in splits
                ][:MAX_PLANS]
            if prov_part and not ward_part:
                if not street_part:
                    return [{"street": "", "ward": "", "province": prov_part}]
                splits = self._segment_two_fields_unmarked(street_part, "street", "ward")
                return [
                    {"street": s, "ward": w, "province": prov_part}
                    for s, w in splits
                ][:MAX_PLANS]
            return [{"street": street_part, "ward": ward_part, "province": prov_part}]
        return self._segment_unmarked(text)

    def segment_address(self, address: str) -> list[dict[Field, str]]:
        text = unicodedata.normalize("NFC", address).strip()
        if not text:
            return [{"street": "", "ward": "", "province": ""}]
        if "," in text:
            return self._segment_comma_parts(text.split(","))
        if ";" in text:
            return self._segment_comma_parts(text.split(";"))
        return self._segment_no_comma(text)

    def prepare(self, address: str) -> list[Plan]:
        if not address or not address.strip():
            return [{field: FieldPlan("missing") for field in FIELDS}]

        raw_plans = self.segment_address(address)
        plans: list[Plan] = []
        seen: set[tuple[tuple[str, str, str], ...]] = set()
        for raw_plan in raw_plans:
            plan: dict[Field, FieldPlan] = {
                field: self._build_field_plan(raw_plan.get(field, ""), field)
                for field in FIELDS
            }
            sig = tuple((plan[f].status, plan[f].query, plan[f].name) for f in FIELDS)
            if sig not in seen:
                seen.add(sig)
                plans.append(plan)
            if len(plans) >= MAX_PLANS:
                break
        return plans

    def select(self, evaluated_plans: Sequence[EvaluatedPlan]) -> Address:
        if not evaluated_plans:
            return dict.fromkeys(FIELDS, "")

        best_key: tuple[float, int, int, float, float, int] | None = None
        best_address: Address = dict.fromkeys(FIELDS, "")

        for idx, (plan, ranked_by_field) in enumerate(evaluated_plans):
            address: Address = {}
            total_score = 0.0
            exact_count = 0
            matched_count = 0
            sum_rerank = 0.0
            sum_retrieval = 0.0

            for field in FIELDS:
                state = plan[field]
                if state.status == "missing":
                    address[field] = ""
                    continue

                if state.status == "resolved":
                    address[field] = state.name
                    span_tokens = max(1, len(state.query.split())) if state.query.strip() else 1
                    total_score += 1.15 * span_tokens
                    exact_count += 1
                    matched_count += 1
                    sum_rerank += 1.0
                    sum_retrieval += 1.0
                    continue

                span_tokens = max(1, len(state.query.split())) if state.query.strip() else 1
                ranked = ranked_by_field.get(field, ())
                eligible = [row for row in ranked if row.score >= self.threshold]
                if eligible:
                    winner = min(eligible, key=rank_key)
                    address[field] = winner.candidate.name
                    total_score += (winner.score * winner.score) * span_tokens
                    matched_count += 1
                    sum_rerank += winner.score
                    sum_retrieval += winner.candidate.retrieval_score
                else:
                    address[field] = ""
                    if state.query.strip():
                        total_score -= 0.25 * span_tokens

            plan_key = (total_score, exact_count, matched_count, sum_rerank, sum_retrieval, -idx)
            if best_key is None or plan_key > best_key:
                best_key = plan_key
                best_address = address

        return best_address


def build(catalog: Catalog, *, threshold: float = DEFAULT_THRESHOLD) -> tuple[Prepare, Select]:
    processor = AddressPreprocessor(catalog, threshold=threshold)
    return processor.prepare, processor.select
