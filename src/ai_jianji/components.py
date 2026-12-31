from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from .core import (
    Canvas,
    ClipTransform,
    Cue,
    KeywordCue,
    MediaClip,
    SafeArea,
    TextCue,
    Timeline,
    Track,
    VideoCrop,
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
    crop: VideoCrop | None = None
    transform: ClipTransform | None = None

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
                    crop=self.crop,
                    transform=self.transform,
                ),
            ),
        )


@dataclass(frozen=True)
class SplitPane:
    src: str
    track_name: str
    clip_id: str
    crop: VideoCrop
    transform: ClipTransform
    volume: float = 1.0
    duration: float | None = None

    def __post_init__(self) -> None:
        if not self.src:
            raise ValueError("Split pane source is required")
        if not self.track_name:
            raise ValueError("Split pane track name is required")
        if not self.clip_id:
            raise ValueError("Split pane clip id is required")
        if self.volume < 0:
            raise ValueError("Split pane volume cannot be negative")
        if self.duration is not None and self.duration <= 0:
            raise ValueError("Split pane duration must be positive")

    def build_track(self, *, role: str) -> Track:
        return Track(
            name=self.track_name,
            kind="video",
            role=role,
            clips=(
                MediaClip(
                    id=self.clip_id,
                    src=self.src,
                    duration=self.duration,
                    volume=self.volume,
                    fit="contain",
                    crop=self.crop,
                    transform=self.transform,
                ),
            ),
        )


@dataclass(frozen=True)
class StackSplit:
    """上下两个视频分区的声明式组件。"""

    top: SplitPane
    bottom: SplitPane

    @classmethod
    def same_source_5x5(
        cls,
        src: str,
        *,
        duration: float | None = None,
        crop: VideoCrop | None = None,
        top_volume: float = 1.0,
        bottom_volume: float = 0.0,
        top_clip_id: str = "split_top",
        bottom_clip_id: str = "split_bottom",
        top_track_name: str = "上方人物-裁剪",
        bottom_track_name: str = "下方人物-裁剪",
    ) -> "StackSplit":
        shared_crop = crop or VideoCrop.vertical(top=0.04, bottom=0.54)
        return cls(
            top=SplitPane(
                src=src,
                track_name=top_track_name,
                clip_id=top_clip_id,
                crop=shared_crop,
                transform=ClipTransform(y=0.5),
                volume=top_volume,
                duration=duration,
            ),
            bottom=SplitPane(
                src=src,
                track_name=bottom_track_name,
                clip_id=bottom_clip_id,
                crop=shared_crop,
                transform=ClipTransform(y=-0.5),
                volume=bottom_volume,
                duration=duration,
            ),
        )

    def build(self) -> tuple[Track, Track]:
        # 与已验证的剪映草稿保持一致：下方轨先写入，上方轨位于上层。
        return (
            self.bottom.build_track(role="split_bottom"),
            self.top.build_track(role="split_top"),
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

    def add(self, component: object):
        if isinstance(component, SafeZone):
            self.safe_zone = component
            return self
        if not hasattr(component, "build"):
            raise TypeError(f"Unsupported component: {type(component).__name__}")
        built = component.build()
        if isinstance(built, Track):
            self._tracks.append(built)
        elif isinstance(built, (tuple, list)):
            for track in built:
                if not isinstance(track, Track):
                    raise TypeError("Component build() must return Track objects")
                self._tracks.append(track)
        else:
            raise TypeError("Component build() must return a Track or tracks")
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
