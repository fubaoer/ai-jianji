from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Literal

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


SplitDirection = Literal["top-bottom", "left-right"]


@dataclass(frozen=True)
class SplitScreen:
    """两个媒体分区的通用二分屏组件。"""

    first: SplitPane
    second: SplitPane
    direction: SplitDirection = "top-bottom"
    ratio: tuple[float, float] = (0.5, 0.5)

    def __post_init__(self) -> None:
        if self.direction not in {"top-bottom", "left-right"}:
            raise ValueError(f"Unsupported split direction: {self.direction}")
        if len(self.ratio) != 2 or self.ratio != (0.5, 0.5):
            raise ValueError("当前 SplitScreen 只支持 50:50 等分")

    @classmethod
    def same_source_50_50(
        cls,
        src: str,
        *,
        direction: SplitDirection = "top-bottom",
        duration: float | None = None,
        crop: VideoCrop | None = None,
        first_volume: float = 1.0,
        second_volume: float = 0.0,
        first_clip_id: str = "split_first",
        second_clip_id: str = "split_second",
        first_track_name: str | None = None,
        second_track_name: str | None = None,
    ) -> "SplitScreen":
        if direction == "top-bottom":
            shared_crop = crop or VideoCrop.vertical(top=0.04, bottom=0.54)
            first_transform = ClipTransform(y=0.5)
            second_transform = ClipTransform(y=-0.5)
            default_first_name = "上方素材"
            default_second_name = "下方素材"
        else:
            shared_crop = crop or VideoCrop.vertical(
                left=0.25,
                right=0.75,
                top=0.0,
                bottom=1.0,
            )
            first_transform = ClipTransform(x=-0.5)
            second_transform = ClipTransform(x=0.5)
            default_first_name = "左方素材"
            default_second_name = "右方素材"

        return cls(
            direction=direction,
            first=SplitPane(
                src=src,
                track_name=first_track_name or default_first_name,
                clip_id=first_clip_id,
                crop=shared_crop,
                transform=first_transform,
                volume=first_volume,
                duration=duration,
            ),
            second=SplitPane(
                src=src,
                track_name=second_track_name or default_second_name,
                clip_id=second_clip_id,
                crop=shared_crop,
                transform=second_transform,
                volume=second_volume,
                duration=duration,
            ),
        )

    def build(self) -> tuple[Track, Track]:
        if self.direction == "top-bottom":
            first_role = "split_top"
            second_role = "split_bottom"
        else:
            first_role = "split_left"
            second_role = "split_right"
        # 与已验证的剪映草稿保持一致：第二分区先写入，第一分区位于上层。
        return (
            self.second.build_track(role=second_role),
            self.first.build_track(role=first_role),
        )


@dataclass(frozen=True)
class StackSplit:
    """兼容旧接口的上下分屏组件；新代码优先使用 SplitScreen。"""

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
        split = SplitScreen.same_source_50_50(
            src,
            direction="top-bottom",
            duration=duration,
            crop=crop,
            first_volume=top_volume,
            second_volume=bottom_volume,
            first_clip_id=top_clip_id,
            second_clip_id=bottom_clip_id,
            first_track_name=top_track_name,
            second_track_name=bottom_track_name,
        )
        return cls(
            top=split.first,
            bottom=split.second,
        )

    def build(self) -> tuple[Track, Track]:
        return SplitScreen(
            first=self.top,
            second=self.bottom,
            direction="top-bottom",
        ).build()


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
