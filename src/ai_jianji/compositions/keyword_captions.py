from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

from ..components import Caption, KeywordEmphasis, SafeZone, TimelineBuilder, Video
from ..core import Canvas, Cue, KeywordCue, Timeline
from ..themes import YANBO_THREE_COLOR, Theme


COLOR_ROLES = ("blue", "red", "yellow")
DEFAULT_CANVAS = Canvas(width=1080, height=1440, fps=30)

_CLAUSE_SPLIT = re.compile(r"[，。！？；：、,.!?;:\s]+")
_QUANTITY_PATTERN = re.compile(
    r"\d|[零一二三四五六七八九十百千万亿两]+"
    r"(?:年|个月|月|天|小时|分钟|秒|次|倍|万|亿|块|元|岁|人)"
)
_SENTENCE_END = re.compile(r"(?<=[。！？!?；;])")
_CLAUSE_END = re.compile(r"(?<=[，,、：:])")
_RESULT_MARKERS = (
    "结果",
    "成功",
    "完成",
    "实现",
    "突破",
    "第一",
    "冠军",
    "赚到",
    "涨粉",
    "拿到",
    "做到",
    "搞定",
    "赢了",
    "翻倍",
    "逆袭",
    "答案",
)
_CONFLICT_MARKERS = (
    "但是",
    "却",
    "竟然",
    "居然",
    "没想到",
    "其实",
    "不是",
    "反而",
    "偏偏",
    "错",
    "失败",
    "坑",
    "骗",
    "真相",
    "问题",
    "争议",
    "质疑",
    "冲突",
)
_EMOTION_MARKERS = (
    "崩溃",
    "后悔",
    "心酸",
    "痛",
    "难过",
    "焦虑",
    "愤怒",
    "激动",
    "感动",
    "开心",
    "害怕",
    "绝望",
    "委屈",
    "心疼",
    "哭",
    "笑",
    "气",
)
_ENTITY_MARKERS = (
    "公司",
    "品牌",
    "团队",
    "平台",
    "大学",
    "学院",
    "机构",
    "老师",
    "导师",
    "创始人",
    "主播",
    "博主",
    "明星",
    "电影",
    "课程",
    "产品",
    "软件",
    "工具",
    "剪映",
    "抖音",
    "微信",
    "小红书",
    "知乎",
    "微博",
    "淘宝",
    "京东",
    "OpenAI",
    "ChatGPT",
    "DeepSeek",
)
_ENTITY_PATTERN = re.compile(
    r"[《「『“\"][^》」』”\"]+[》」』”\"]|[A-Za-z][A-Za-z0-9.+-]{1,}"
)
SEMANTIC_CATEGORIES = ("number", "result", "conflict", "emotion", "entity", "topic")
_CATEGORY_COLOR_ROLES = {
    "number": "blue",
    "result": "blue",
    "conflict": "red",
    "emotion": "red",
    "entity": "yellow",
    "topic": "yellow",
}
DEFAULT_MAX_CHARS = 18
_COLOR_ALIASES = {
    "blue": "blue",
    "蓝": "blue",
    "蓝色": "blue",
    "亮蓝": "blue",
    "red": "red",
    "红": "red",
    "红色": "red",
    "朱红": "red",
    "yellow": "yellow",
    "黄": "yellow",
    "黄色": "yellow",
    "暖黄": "yellow",
}
# 口播稿行首时间范围：[00:00-00:03] 文本 | 关键词=blue，也支持 0.0-3.1 这类秒数。
_TIMED_LINE = re.compile(
    r"^\s*\[?\s*(?P<start>\d+(?::\d+){0,2}(?:\.\d+)?)\s*"
    r"(?:-|–|—|~|至|到)\s*"
    r"(?P<end>\d+(?::\d+){0,2}(?:\.\d+)?)\s*\]?\s*(?P<rest>.*)$"
)
_KEYWORD_SOURCES = ("explicit", "keywords-file", "auto")


class KeywordCaptionInputError(ValueError):
    """关键词字幕的口播输入缺失、时间戳不足或格式不合法。"""


def _normalize_color_role(value: Any, *, where: str) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    role = _COLOR_ALIASES.get(text) or _COLOR_ALIASES.get(text.casefold())
    if role is None:
        raise KeywordCaptionInputError(
            f"{where} 的强调色无效：{value!r}；只支持 blue / red / yellow"
        )
    return role


def _parse_time(token: str) -> float:
    text = token.strip()
    if ":" in text:
        parts = text.split(":")
        if not 1 <= len(parts) <= 3:
            raise KeywordCaptionInputError(f"无法解析时间：{token!r}")
        try:
            numbers = [float(part) for part in parts]
        except ValueError as exc:
            raise KeywordCaptionInputError(f"无法解析时间：{token!r}") from exc
        total = 0.0
        for number in numbers:
            total = total * 60 + number
        return total
    try:
        return float(text)
    except ValueError as exc:
        raise KeywordCaptionInputError(f"无法解析时间：{token!r}") from exc


@dataclass(frozen=True)
class KeywordCaption:
    """一条正文片段及与其对应的一个强调关键词。"""

    id: str
    text: str
    start: float
    end: float
    keyword: str
    color_role: str
    keyword_source: str = "explicit"
    semantic_category: str = ""

    def __post_init__(self) -> None:
        if not self.id:
            raise KeywordCaptionInputError("正文片段 id 不能为空")
        if not self.text:
            raise KeywordCaptionInputError(f"正文片段 {self.id} 的文本不能为空")
        if not self.keyword:
            raise KeywordCaptionInputError(f"正文片段 {self.id} 缺少强调关键词")
        if self.start < 0 or self.end <= self.start:
            raise KeywordCaptionInputError(
                f"正文片段 {self.id} 的时间范围无效：{self.start}-{self.end}"
            )
        if self.color_role not in COLOR_ROLES:
            raise KeywordCaptionInputError(
                f"强调色只能是 blue / red / yellow，收到：{self.color_role!r}"
            )
        if self.keyword not in self.text:
            raise KeywordCaptionInputError(
                f"强调关键词「{self.keyword}」不在正文片段「{self.text}」中；"
                "关键词只重复正文内容，不新增文案。"
            )
        if self.keyword_source not in _KEYWORD_SOURCES:
            raise KeywordCaptionInputError(
                f"未知的关键词来源：{self.keyword_source!r}"
            )
        if not self.semantic_category:
            object.__setattr__(
                self,
                "semantic_category",
                classify_keyword(self.keyword)[0],
            )
        elif self.semantic_category not in SEMANTIC_CATEGORIES:
            raise KeywordCaptionInputError(
                f"未知的语义分类：{self.semantic_category!r}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "text": self.text,
            "start": self.start,
            "end": self.end,
            "keyword": self.keyword,
            "color_role": self.color_role,
            "keyword_source": self.keyword_source,
            "semantic_category": self.semantic_category,
        }


@dataclass(frozen=True)
class _RawCue:
    id: str
    text: str
    start: float
    end: float
    keyword: str | None = None
    color_role: str | None = None


def _segment_keyword(
    segment: dict[str, Any],
    index: int,
) -> tuple[str | None, str | None]:
    keyword_value = segment.get("keyword")
    keywords_value = segment.get("keywords")
    raw_color = segment.get("color", segment.get("color_role"))

    keyword: str | None = None
    color = raw_color
    if keyword_value is not None:
        if isinstance(keyword_value, dict):
            keyword = str(keyword_value.get("text") or "").strip() or None
            color = keyword_value.get("color", keyword_value.get("color_role", color))
        else:
            keyword = str(keyword_value).strip() or None

    if keywords_value is not None:
        if not isinstance(keywords_value, list):
            raise KeywordCaptionInputError(f"第 {index} 段的 keywords 必须是数组")
        if keyword is not None and keywords_value:
            raise KeywordCaptionInputError(
                f"第 {index} 段同时提供了 keyword 和 keywords，只能保留一个"
            )
        if len(keywords_value) > 1:
            raise KeywordCaptionInputError(
                f"第 {index} 段提供了 {len(keywords_value)} 个关键词；"
                "每句正文只支持一个强调关键词"
            )
        if keywords_value:
            item = keywords_value[0]
            if isinstance(item, dict):
                keyword = str(item.get("text") or "").strip() or None
                color = item.get("color", item.get("color_role", color))
            else:
                keyword = str(item).strip() or None

    color_role = _normalize_color_role(color, where=f"第 {index} 段")
    if color_role is not None and keyword is None:
        raise KeywordCaptionInputError(
            f"第 {index} 段设置了强调色但没有提供关键词"
        )
    return keyword, color_role


def _hard_split(text: str, max_chars: int) -> list[str]:
    chunks: list[str] = []
    remaining = text.strip()
    punctuation = "，,、：:；;。！？!? "
    while len(remaining) > max_chars:
        # 剩余长度不超过两倍上限时尽量均分，避免切出过短的尾巴或切断词语。
        target = (
            (len(remaining) + 1) // 2
            if len(remaining) <= 2 * max_chars
            else max_chars
        )
        upper = min(max_chars, len(remaining) - 1)
        lower = max(1, target - 2)
        cut = target
        for index in range(upper, lower - 1, -1):
            if remaining[index] in punctuation:
                cut = index + 1
                break
        chunks.append(remaining[:cut].strip())
        remaining = remaining[cut:].strip()
    if remaining:
        chunks.append(remaining)
    return [chunk for chunk in chunks if chunk]


def _split_text_units(text: str, max_chars: int) -> list[str]:
    """按句末标点、逗号顿号与长度上限把正文切成字幕单元，不丢字。"""
    stripped = text.strip()
    if max_chars <= 0 or len(stripped) <= max_chars:
        return [stripped]
    sentences = [
        part.strip()
        for part in _SENTENCE_END.split(stripped)
        if part.strip()
    ]
    units: list[str] = []
    for sentence in sentences:
        if len(sentence) <= max_chars:
            units.append(sentence)
            continue
        clauses = [
            part.strip()
            for part in _CLAUSE_END.split(sentence)
            if part.strip()
        ]
        merged: list[str] = []
        current = ""
        for clause in clauses:
            if len(clause) > max_chars:
                if current:
                    merged.append(current)
                    current = ""
                merged.extend(_hard_split(clause, max_chars))
                continue
            if not current:
                current = clause
            elif len(current) + len(clause) <= max_chars:
                current += clause
            else:
                merged.append(current)
                current = clause
        if current:
            merged.append(current)
        units.extend(merged)
    return units or [stripped]


def _split_raw_cue(cue: _RawCue, max_chars: int) -> list[_RawCue]:
    if max_chars <= 0:
        return [cue]
    units = _split_text_units(cue.text, max_chars)
    if len(units) <= 1:
        return [cue]
    span = cue.end - cue.start
    if span < 0.05 * len(units):
        # 时间过短时不再拆分，避免产生零时长片段。
        return [cue]

    weights = [max(1, len(unit)) for unit in units]
    total = sum(weights)
    result: list[_RawCue] = []
    cursor = cue.start
    accumulated = 0
    for index, (unit, weight) in enumerate(zip(units, weights), start=1):
        accumulated += weight
        if index == len(units):
            end = cue.end
        else:
            end = round(cue.start + span * accumulated / total, 3)
            end = max(end, round(cursor + 0.001, 3))
            end = min(end, cue.end)
        if end <= cursor:
            break
        keyword = cue.keyword if cue.keyword and cue.keyword in unit else None
        color_role = cue.color_role if keyword is not None else None
        result.append(
            _RawCue(
                id=f"{cue.id}.{index}",
                text=unit,
                start=cursor,
                end=end,
                keyword=keyword,
                color_role=color_role,
            )
        )
        cursor = end

    if not result:
        return [cue]
    last = result[-1]
    if last.end < cue.end:
        result[-1] = _RawCue(
            last.id,
            last.text,
            last.start,
            cue.end,
            last.keyword,
            last.color_role,
        )
    return result


def _split_cues(cues: Sequence[_RawCue], max_chars: int) -> tuple[_RawCue, ...]:
    if max_chars <= 0:
        return tuple(cues)
    expanded: list[_RawCue] = []
    for cue in cues:
        expanded.extend(_split_raw_cue(cue, max_chars))
    return tuple(expanded)


def parse_transcript_data(
    data: Any,
    duration: float,
    *,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> tuple[_RawCue, ...]:
    """解析口播转写 JSON（segments/start/end/text，可选 keyword/keywords）。"""
    if duration <= 0:
        raise KeywordCaptionInputError("视频时长必须大于 0")
    if not isinstance(data, dict):
        raise KeywordCaptionInputError(
            "口播转写 JSON 根节点必须是对象，并包含 segments 数组"
        )
    segments = data.get("segments")
    if not isinstance(segments, list):
        raise KeywordCaptionInputError("口播转写 JSON 必须包含 segments 数组")

    cues: list[_RawCue] = []
    previous_end = 0.0
    for index, segment in enumerate(segments, start=1):
        if not isinstance(segment, dict):
            continue
        text = str(segment.get("text") or "").strip()
        if not text:
            continue
        try:
            raw_start = float(segment.get("start", 0.0))
            raw_end = float(segment.get("end", raw_start))
        except (TypeError, ValueError) as exc:
            raise KeywordCaptionInputError(
                f"口播转写第 {index} 段的 start/end 不是数字"
            ) from exc
        start = max(previous_end, raw_start)
        end = min(float(duration), raw_end)
        if end <= start:
            continue
        keyword, color_role = _segment_keyword(segment, index)
        cue_id = str(segment.get("id") or index)
        cues.append(
            _RawCue(
                id=cue_id,
                text=text,
                start=start,
                end=end,
                keyword=keyword,
                color_role=color_role,
            )
        )
        previous_end = end

    if not cues:
        raise KeywordCaptionInputError(
            "口播转写中没有可用的带时间句子；请检查 segments/start/end/text 是否完整，"
            "并确认时间范围落在视频时长内"
        )
    return _split_cues(cues, max_chars)


def _parse_keyword_annotation(
    annotation: str,
    line_number: int,
) -> tuple[str, str | None]:
    parts = [
        part.strip()
        for part in re.split(r"[,，、]", annotation)
        if part.strip()
    ]
    if not parts:
        raise KeywordCaptionInputError(f"口播稿第 {line_number} 行的关键词为空")
    if len(parts) > 1:
        raise KeywordCaptionInputError(
            f"口播稿第 {line_number} 行提供了 {len(parts)} 个关键词；"
            "每句正文只支持一个强调关键词"
        )
    keyword_text, separator, color_text = parts[0].replace("＝", "=").partition("=")
    keyword = keyword_text.strip()
    if not keyword:
        raise KeywordCaptionInputError(f"口播稿第 {line_number} 行的关键词为空")
    color_role = (
        _normalize_color_role(color_text, where=f"口播稿第 {line_number} 行")
        if separator
        else None
    )
    return keyword, color_role


def parse_script_text(
    content: str,
    duration: float,
    *,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> tuple[_RawCue, ...]:
    """解析带时间戳的口播稿文本。

    每行格式：``[mm:ss-mm:ss] 正文文本 | 关键词=blue``（关键词与颜色可省略）。
    缺少时间戳时直接报错，要求先提供口播转写，不凭空编造时间轴。
    """
    if duration <= 0:
        raise KeywordCaptionInputError("视频时长必须大于 0")

    cues: list[_RawCue] = []
    previous_end = 0.0
    for line_number, raw_line in enumerate(content.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = _TIMED_LINE.match(line)
        if not match:
            preview = line[:24]
            raise KeywordCaptionInputError(
                f"口播稿第 {line_number} 行缺少时间戳：{preview}…；"
                "需要 [mm:ss-mm:ss] 正文 | 关键词=blue 的格式。"
                "如果只有纯口播稿，请先转写为带时间戳的转写 JSON（--transcript），"
                "不会凭空编造字幕时间轴。"
            )
        start = _parse_time(match.group("start"))
        end = _parse_time(match.group("end"))
        if end <= start:
            raise KeywordCaptionInputError(
                f"口播稿第 {line_number} 行的时间范围无效：{start}-{end}"
            )
        rest = match.group("rest").strip()
        if not rest:
            raise KeywordCaptionInputError(f"口播稿第 {line_number} 行缺少正文文本")

        text_part, keyword_part = rest, ""
        for separator in ("|", "｜"):
            if separator in rest:
                text_part, keyword_part = rest.split(separator, 1)
                break
        text = text_part.strip()
        if not text:
            raise KeywordCaptionInputError(f"口播稿第 {line_number} 行缺少正文文本")

        keyword: str | None = None
        color_role: str | None = None
        if keyword_part.strip():
            keyword, color_role = _parse_keyword_annotation(
                keyword_part,
                line_number,
            )

        clamped_start = max(previous_end, start)
        clamped_end = min(float(duration), end)
        if clamped_end <= clamped_start:
            continue
        cues.append(
            _RawCue(
                id=f"s{line_number}",
                text=text,
                start=clamped_start,
                end=clamped_end,
                keyword=keyword,
                color_role=color_role,
            )
        )
        previous_end = clamped_end

    if not cues:
        raise KeywordCaptionInputError("口播稿中没有可用的带时间句子")
    return _split_cues(cues, max_chars)


def _keyword_item(item: Any, *, where: str) -> tuple[str, str | None]:
    if isinstance(item, str):
        keyword = item.strip()
        if not keyword:
            raise KeywordCaptionInputError(f"{where} 的关键词为空")
        return keyword, None
    if isinstance(item, dict):
        keyword = str(
            item.get("text") or item.get("keyword") or item.get("name") or ""
        ).strip()
        if not keyword:
            raise KeywordCaptionInputError(f"{where} 的关键词为空")
        color = item.get("color", item.get("color_role"))
        return keyword, _normalize_color_role(color, where=where)
    raise KeywordCaptionInputError(
        f"{where} 的关键词必须是字符串或包含 text 的对象"
    )


def _parse_keyword_json(data: Any) -> tuple[tuple[str, str | None], ...]:
    if isinstance(data, list):
        return tuple(
            _keyword_item(item, where=f"关键词表第 {index} 项")
            for index, item in enumerate(data, start=1)
        )
    if isinstance(data, dict):
        if isinstance(data.get("keywords"), list):
            return _parse_keyword_json(data["keywords"])
        pairs: list[tuple[str, str | None]] = []
        for keyword, color in data.items():
            text = str(keyword).strip()
            if not text:
                raise KeywordCaptionInputError("关键词表存在空关键词")
            pairs.append(
                (
                    text,
                    _normalize_color_role(color, where=f"关键词「{text}」"),
                )
            )
        return tuple(pairs)
    raise KeywordCaptionInputError("关键词表 JSON 必须是数组或对象")


def _parse_keyword_lines(content: str) -> tuple[tuple[str, str | None], ...]:
    pairs: list[tuple[str, str | None]] = []
    for line_number, raw_line in enumerate(content.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        keyword_text, separator, color_text = line.replace("＝", "=").partition("=")
        keyword = keyword_text.strip()
        if not keyword:
            raise KeywordCaptionInputError(f"关键词表第 {line_number} 行的关键词为空")
        color_role = (
            _normalize_color_role(color_text, where=f"关键词表第 {line_number} 行")
            if separator and color_text.strip()
            else None
        )
        pairs.append((keyword, color_role))
    return tuple(pairs)


def load_keyword_list(
    path: str | Path,
) -> tuple[tuple[str, str | None], ...]:
    """读取关键词表：JSON 数组/对象，或每行 ``关键词=颜色`` 的文本文件。"""
    file_path = Path(path).expanduser()
    try:
        content = file_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise KeywordCaptionInputError(f"无法读取关键词表：{file_path}") from exc
    if file_path.suffix.lower() == ".json":
        try:
            data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise KeywordCaptionInputError(
                f"关键词表不是合法 JSON：{file_path}"
            ) from exc
        return _parse_keyword_json(data)
    return _parse_keyword_lines(content)


def classify_keyword(keyword: str) -> tuple[str, str]:
    """按烟波宋三色语义把关键词归类，返回 (semantic_category, color_role)。

    分类顺序：number（数字/数量）→ result（结果/成果）→ conflict（冲突/转折）
    → emotion（情绪）→ entity（品牌/人名/机构/专名）→ topic（默认主题）。
    同一关键词命中多个类别时取排在前面的类别；对应颜色最多三色。
    """
    if _QUANTITY_PATTERN.search(keyword):
        return "number", _CATEGORY_COLOR_ROLES["number"]
    if any(marker in keyword for marker in _RESULT_MARKERS):
        return "result", _CATEGORY_COLOR_ROLES["result"]
    if any(marker in keyword for marker in _CONFLICT_MARKERS):
        return "conflict", _CATEGORY_COLOR_ROLES["conflict"]
    if any(marker in keyword for marker in _EMOTION_MARKERS):
        return "emotion", _CATEGORY_COLOR_ROLES["emotion"]
    if _ENTITY_PATTERN.search(keyword) or any(
        marker in keyword for marker in _ENTITY_MARKERS
    ):
        return "entity", _CATEGORY_COLOR_ROLES["entity"]
    return "topic", _CATEGORY_COLOR_ROLES["topic"]


def infer_color_role(keyword: str) -> str:
    """按语义分类推断强调色：数字/结果→蓝，冲突/情绪→红，实体/主题→黄。"""
    return classify_keyword(keyword)[1]


def _clause_score(clause: str) -> int:
    score = min(len(clause), 12)
    category, _ = classify_keyword(clause)
    if category in {"number", "result", "conflict", "emotion"}:
        score += 4
    elif category == "entity":
        score += 3
    if len(clause) > 14:
        score -= 6
    if len(clause) < 3:
        score -= 2
    return score


def extract_keyword(text: str) -> str:
    """从正文中按分句识别一个强调关键词（只取正文子串）。

    对分句打分：含数字、结果、冲突、情绪或实体线索的短分句优先；
    过长分句降权，同分取更长的分句。
    """
    clauses = [
        clause.strip()
        for clause in _CLAUSE_SPLIT.split(text)
        if len(clause.strip()) >= 2
    ]
    if not clauses:
        stripped = text.strip()
        if not stripped:
            raise KeywordCaptionInputError("无法从空正文中提取关键词")
        return stripped
    best = clauses[0]
    best_score = _clause_score(best)
    for clause in clauses[1:]:
        score = _clause_score(clause)
        if score > best_score or (score == best_score and len(clause) > len(best)):
            best = clause
            best_score = score
    return best


def resolve_keywords(
    raw_cues: Sequence[_RawCue],
    keyword_list: Sequence[tuple[str, str | None]] = (),
    *,
    auto: bool = True,
) -> tuple[KeywordCaption, ...]:
    """为每条正文片段确定唯一关键词和强调色。

    优先级：片段自带 keyword > 关键词表中最长命中 > 自动提取（auto=True）。
    """
    captions: list[KeywordCaption] = []
    for cue in raw_cues:
        keyword = cue.keyword
        color_role = cue.color_role
        source = "explicit"

        if keyword is None and keyword_list:
            matches = [
                (item, index)
                for index, item in enumerate(keyword_list)
                if item[0] in cue.text
            ]
            if matches:
                (keyword, table_color), _ = max(
                    matches,
                    key=lambda pair: (len(pair[0][0]), -pair[1]),
                )
                color_role = table_color or color_role
                source = "keywords-file"

        if keyword is None:
            if not auto:
                raise KeywordCaptionInputError(
                    f"正文片段 {cue.id} 没有关键词：请在转写中提供 keyword、"
                    "传入 --keywords 关键词表，或去掉 --no-auto-keywords 允许自动提取"
                )
            keyword = extract_keyword(cue.text)
            source = "auto"

        category, inferred_role = classify_keyword(keyword)
        if color_role is None:
            color_role = inferred_role

        captions.append(
            KeywordCaption(
                id=cue.id,
                text=cue.text,
                start=cue.start,
                end=cue.end,
                keyword=keyword,
                color_role=color_role,
                keyword_source=source,
                semantic_category=category,
            )
        )
    return tuple(captions)


def load_keyword_captions(
    input_path: str | Path,
    duration: float,
    *,
    keywords_path: str | Path | None = None,
    auto_keywords: bool = True,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> tuple[KeywordCaption, ...]:
    """读取口播转写 JSON 或带时间戳口播稿，生成正文 + 关键词片段。

    ``max_chars`` 控制自动分句的字数上限；传 0 关闭自动分句。
    """
    if max_chars < 0:
        raise KeywordCaptionInputError("max_chars 不能为负数；传 0 表示关闭自动分句")
    path = Path(input_path).expanduser()
    try:
        content = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise KeywordCaptionInputError(f"无法读取口播输入文件：{path}") from exc

    if path.suffix.lower() == ".json":
        try:
            data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise KeywordCaptionInputError(
                f"口播转写不是合法 JSON：{path}"
            ) from exc
        raw_cues = parse_transcript_data(data, duration, max_chars=max_chars)
    else:
        raw_cues = parse_script_text(content, duration, max_chars=max_chars)

    keyword_list = load_keyword_list(keywords_path) if keywords_path else ()
    return resolve_keywords(raw_cues, keyword_list, auto=auto_keywords)


@dataclass(frozen=True)
class KeywordCaptions:
    """烟波宋三色双轨关键词字幕组合：视频 + 独立正文轨 + 独立强调词轨。"""

    source: str
    captions: tuple[KeywordCaption, ...]
    duration: float
    name: str = "关键词字幕"
    theme: Theme = YANBO_THREE_COLOR
    canvas: Canvas = DEFAULT_CANVAS
    safe_zone: SafeZone = field(default_factory=SafeZone)

    def build_timeline(self) -> Timeline:
        if not str(self.source).strip():
            raise ValueError("视频素材路径不能为空")
        if self.duration <= 0:
            raise ValueError("Timeline duration must be positive")
        if not self.captions:
            raise KeywordCaptionInputError("至少需要一条带时间的正文片段")

        ordered = sorted(self.captions, key=lambda item: item.start)
        previous_end = 0.0
        for caption in ordered:
            if caption.end > self.duration + 1e-6:
                raise KeywordCaptionInputError(
                    f"正文片段 {caption.id} 超出视频时长 {self.duration}：{caption.end}"
                )
            if caption.start < previous_end - 1e-6:
                raise KeywordCaptionInputError(
                    f"正文片段 {caption.id} 与前一条重叠：{previous_end} > {caption.start}"
                )
            previous_end = caption.end

        body = Caption(
            tuple(
                Cue(
                    caption.id,
                    caption.text,
                    caption.start,
                    caption.end,
                    metadata={
                        "keyword": caption.keyword,
                        "keyword_source": caption.keyword_source,
                    },
                )
                for caption in ordered
            ),
            theme=self.theme,
        )
        emphasis = KeywordEmphasis(
            tuple(
                KeywordCue(
                    caption.id,
                    caption.keyword,
                    caption.start,
                    caption.end,
                    caption.color_role,
                    metadata={
                        "body_cue_id": f"body:{caption.id}",
                        "keyword_source": caption.keyword_source,
                        "semantic_category": caption.semantic_category,
                    },
                )
                for caption in ordered
            ),
            theme=self.theme,
        )
        return (
            TimelineBuilder(self.name, self.canvas, safe_zone=self.safe_zone)
            .add(Video(str(self.source)))
            .add(body)
            .add(emphasis)
            .build(
                duration=self.duration,
                metadata={
                    "composition": "keyword-captions",
                    "theme": self.theme.name,
                    "caption_count": len(ordered),
                    "keyword_count": len(ordered),
                },
            )
        )


def build_keyword_captions_timeline(
    *,
    source: str | Path,
    captions: Sequence[KeywordCaption],
    duration: float,
    name: str = "关键词字幕",
    theme: Theme = YANBO_THREE_COLOR,
    canvas: Canvas = DEFAULT_CANVAS,
    safe_zone: SafeZone | None = None,
) -> Timeline:
    """构建可直接交给 TimelineValidator 与 LocalJianyingBackend 的统一 Timeline。"""
    return KeywordCaptions(
        source=str(source),
        captions=tuple(captions),
        duration=duration,
        name=name,
        theme=theme,
        canvas=canvas,
        safe_zone=safe_zone or SafeZone(),
    ).build_timeline()


def keyword_captions_summary(
    captions: Sequence[KeywordCaption],
) -> dict[str, Any]:
    ordered = sorted(captions, key=lambda item: item.start)
    return {
        "caption_count": len(ordered),
        "keyword_count": len(ordered),
        "colors_used": sorted(
            {item.color_role for item in ordered},
            key=COLOR_ROLES.index,
        ),
        "semantic_categories": sorted(
            {item.semantic_category for item in ordered},
            key=SEMANTIC_CATEGORIES.index,
        ),
        "captions": [item.to_dict() for item in ordered],
    }
