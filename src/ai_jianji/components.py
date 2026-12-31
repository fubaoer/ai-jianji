from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from .core import (
    Canvas,
    Cue,
    KeywordCue,
    MediaClip,
    SafeArea,
    TextCue,
    Timeline,
    Track,
)
from .themes import SAFE_VERTICAL_3X4, YANBO_THREE_COLOR, Theme


@dataclass(frozen=True)
class Video:
    src: str
    clip_id: str = "source_video"
    track_name: str = "原视频"
    start: float = 0.0
    duration: float | None = None
    volume: float = 1.0
    fit: str = "contain"

    def build(self) -> Track:
        return Track(
            name=self.track_name,
            kind="video",
            role="source",
            clips=(
                MediaClip(
                    id=self.clip_id,
                    src=self.src,
                    start=self.start,
                    duration=self.duration,
                    volume=self.volume,
                    fit=self.fit,
                ),
            ),
        )


@dataclass(frozen=True)
class Caption:
    cues: tuple[Cue, ...]
    theme: Theme = YANBO_THREE_COLOR
    track_name: str = "正文"
    prefix: str = "body"

    def build(self) -> Track:
        style = self.theme.body_style()
        return Track(
            name=self.track_name,
            kind="text",
            role="body",
            clips=tuple(
                TextCue(
                    id=f"{self.prefix}:{cue.id}",
                    text=cue.text,
                    start=cue.start,
                    end=cue.end,
                    style=style,
                    role="body",
                    metadata=cue.metadata,
                )
                for cue in self.cues
            ),
        )


@dataclass(frozen=True)
class KeywordEmphasis:
    cues: tuple[KeywordCue, ...]
    theme: Theme = YANBO_THREE_COLOR
    track_name: str = "强调词"
    prefix: str = "emphasis"

    def build(self) -> Track:
        return Track(
            name=self.track_name,
            kind="text",
            role="emphasis",
            clips=tuple(
                TextCue(
                    id=f"{self.prefix}:{cue.id}",
                    text=cue.text,
                    start=cue.start,
                    end=cue.end,
                    style=self.theme.emphasis_style(cue.color_role),
                    role="emphasis",
                    metadata={
                        **cue.metadata,
                        "color_role": cue.color_role,
                    },
                )
                for cue in self.cues
            ),
        )


@dataclass(frozen=True)
class Title:
    cues: tuple[Cue, ...]
    theme: Theme = YANBO_THREE_COLOR
    track_name: str = "标题"
    prefix: str = "title"

    def build(self) -> Track:
        style = self.theme.title_style()
        return Track(
            name=self.track_name,
            kind="text",
            role="title",
            clips=tuple(
                TextCue(
                    id=f"{self.prefix}:{cue.id}",
                    text=cue.text,
                    start=cue.start,
                    end=cue.end,
                    style=style,
                    role="title",
                    metadata=cue.metadata,
                )
                for cue in self.cues
            ),
        )


@dataclass(frozen=True)
class SafeZone:
    area: SafeArea = SAFE_VERTICAL_3X4
    name: str = "safe-zone"

    def to_safe_area(self) -> SafeArea:
        return self.area


@dataclass
class TimelineBuilder:
    name: str
    canvas: Canvas
    safe_zone: SafeZone = field(default_factory=SafeZone)
    _tracks: list[Track] = field(default_factory=list, init=False, repr=False)

    def add(self, component: Video | Caption | KeywordEmphasis | Title | SafeZone):
        if isinstance(component, SafeZone):
            self.safe_zone = component
            return self
        if not hasattr(component, "build"):
            raise TypeError(f"Unsupported component: {type(component).__name__}")
        self._tracks.append(component.build())
        return self

    def extend(self, components: Iterable[object]) -> "TimelineBuilder":
        for component in components:
            self.add(component)  # type: ignore[arg-type]
        return self

    def build(
        self,
        *,
        duration: float,
        metadata: dict | None = None,
    ) -> Timeline:
        if duration <= 0:
            raise ValueError("Timeline duration must be positive")
        return Timeline(
            name=self.name,
            duration=duration,
            canvas=self.canvas,
            safe_area=self.safe_zone.to_safe_area(),
            tracks=tuple(self._tracks),
            metadata={
                "max_emphasis_colors": 3,
                **(metadata or {}),
            },
        )
