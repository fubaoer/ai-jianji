from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .core import Color, SafeArea, Stroke, TextStyle


@dataclass(frozen=True)
class EmphasisPalette:
    blue: str = "#4DA3FF"
    red: str = "#FF5A4A"
    yellow: str = "#FFD400"

    def role(self, name: str) -> str:
        try:
            return getattr(self, name).upper()
        except AttributeError as exc:
            raise ValueError(
                f"Unknown emphasis color role {name!r}; use blue, red or yellow"
            ) from exc

    def to_dict(self) -> dict[str, str]:
        return {
            "blue": Color(self.blue).value,
            "red": Color(self.red).value,
            "yellow": Color(self.yellow).value,
        }


@dataclass(frozen=True)
class Theme:
    name: str
    font: str
    body_size: float
    body_color: str
    body_stroke_color: str
    stroke_width: float
    body_transform_y: float
    emphasis_size: float
    emphasis_transform_y: float
    palette: EmphasisPalette
    title_size: float = 16.0
    title_transform_y: float = 0.45
    max_emphasis_colors: int = 3
    font_fallbacks: tuple[str, ...] = ()

    def body_style(self) -> TextStyle:
        return TextStyle(
            font=self.font,
            font_fallbacks=self.font_fallbacks,
            size=self.body_size,
            color=Color(self.body_color),
            stroke=Stroke(Color(self.body_stroke_color), self.stroke_width),
            transform_y=self.body_transform_y,
            auto_wrapping=True,
            max_line_width=0.86,
        )

    def emphasis_style(self, color_role: str) -> TextStyle:
        return TextStyle(
            font=self.font,
            font_fallbacks=self.font_fallbacks,
            size=self.emphasis_size,
            color=Color(self.palette.role(color_role)),
            stroke=Stroke(Color(self.body_stroke_color), self.stroke_width),
            transform_y=self.emphasis_transform_y,
            auto_wrapping=False,
            max_line_width=0.86,
        )

    def title_style(self) -> TextStyle:
        return TextStyle(
            font=self.font,
            font_fallbacks=self.font_fallbacks,
            size=self.title_size,
            color=Color(self.body_color),
            stroke=Stroke(Color(self.body_stroke_color), self.stroke_width),
            transform_y=self.title_transform_y,
            auto_wrapping=True,
            max_line_width=0.86,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "font": self.font,
            "font_fallbacks": list(self.font_fallbacks),
            "body_size": self.body_size,
            "body_color": self.body_color,
            "body_stroke_color": self.body_stroke_color,
            "stroke_width": self.stroke_width,
            "body_transform_y": self.body_transform_y,
            "emphasis_size": self.emphasis_size,
            "emphasis_transform_y": self.emphasis_transform_y,
            "palette": self.palette.to_dict(),
            "title_size": self.title_size,
            "title_transform_y": self.title_transform_y,
            "max_emphasis_colors": self.max_emphasis_colors,
        }


YANBO_THREE_COLOR = Theme(
    name="yanbo-three-color",
    font="烟波宋",
    body_size=12.0,
    body_color="#FFFFFF",
    body_stroke_color="#000000",
    stroke_width=40.0,
    body_transform_y=-0.82,
    emphasis_size=14.0,
    emphasis_transform_y=-0.58,
    palette=EmphasisPalette(),
)

# 扶鹰字幕主题：Arial 优先，缺失时回退微软雅黑（再回退剪映内置经典雅黑）；
# 回退链会显式写入文字样式与后端操作记录，不假装 Arial 已生效。
FUYING = Theme(
    name="fuying",
    font="Arial",
    font_fallbacks=("微软雅黑", "经典雅黑"),
    body_size=12.0,
    body_color="#FFFFFF",
    body_stroke_color="#000000",
    stroke_width=40.0,
    body_transform_y=-0.82,
    emphasis_size=14.0,
    emphasis_transform_y=-0.58,
    palette=EmphasisPalette(),
)

THEMES = {
    YANBO_THREE_COLOR.name: YANBO_THREE_COLOR,
    FUYING.name: FUYING,
}


def get_theme(name: str) -> Theme:
    try:
        return THEMES[name]
    except KeyError as exc:
        raise ValueError(
            f"Unknown theme {name!r}; use one of: {', '.join(THEMES)}"
        ) from exc


SAFE_VERTICAL_3X4 = SafeArea(top=0, bottom=120, left=60, right=60)
