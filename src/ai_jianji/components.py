from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Iterable, Literal

from .core import (
    Canvas,
    ClipTransform,
    Color,
    Cue,
    FilterSpec,
    Keyframe,
    KeywordCue,
    MaskSpec,
    MediaClip,
    SafeArea,
    TextCue,
    TextStyle,
    Timeline,
    Track,
    TransitionSpec,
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
    source_start: float = 0.0
    speed: float = 1.0
    fade_in: float = 0.0
    fade_out: float = 0.0
    keyframes: tuple[Keyframe, ...] = ()
    mask: MaskSpec | None = None
    transition: TransitionSpec | None = None
    filter: FilterSpec | None = None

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
                    source_start=self.source_start,
                    speed=self.speed,
                    fade_in=self.fade_in,
                    fade_out=self.fade_out,
                    keyframes=self.keyframes,
                    mask=self.mask,
                    transition=self.transition,
                    filter=self.filter,
                    volume=self.volume,
                    fit=self.fit,
                    crop=self.crop,
                    transform=self.transform,
                ),
            ),
        )


@dataclass(frozen=True)
class Audio:
    """独立音频轨片段：BGM / 音效，支持原生音量、淡入淡出与音量关键帧。"""

    src: str
    clip_id: str = "audio"
    track_name: str = "音频"
    start: float = 0.0
    duration: float | None = None
    source_start: float = 0.0
    volume: float = 1.0
    speed: float = 1.0
    fade_in: float = 0.0
    fade_out: float = 0.0
    keyframes: tuple[Keyframe, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def build(self) -> Track:
        if not self.src:
            raise ValueError("Audio src is required")
        if self.volume < 0:
            raise ValueError("Audio volume cannot be negative")
        return Track(
            name=self.track_name,
            kind="audio",
            role="audio",
            clips=(
                MediaClip(
                    id=self.clip_id,
                    src=self.src,
                    start=self.start,
                    duration=self.duration,
                    source_start=self.source_start,
                    speed=self.speed,
                    volume=self.volume,
                    fade_in=self.fade_in,
                    fade_out=self.fade_out,
                    keyframes=self.keyframes,
                    metadata=self.metadata,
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
    captions: SpeechCaptions | None = None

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
class SpeechCaptions:
    """视频分区内底部口播字幕。"""

    cues: tuple[Cue, ...]
    style: TextStyle
    track_name: str = "口播字幕"
    track_prefix: str = "captions"

    def __post_init__(self) -> None:
        if not self.cues:
            raise ValueError("SpeechCaptions 至少需要一条 Cue")
        if not self.track_name:
            raise ValueError("SpeechCaptions track_name is required")
        if not self.track_prefix:
            raise ValueError("SpeechCaptions track_prefix is required")


@dataclass(frozen=True)
class TextBlock:
    id: str
    text: str
    style: TextStyle

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("Text block id is required")
        if not self.text:
            raise ValueError("Text block text is required")


def _build_pane_background(
    pane: TextPane | TranscriptPane,
    *,
    role: str,
    placement: ClipTransform,
) -> Track:
    if pane.background_source:
        background_src = pane.background_source
        metadata: dict[str, object] = {"pane_role": role}
    else:
        background_src = f"solid:{pane.background_color.value}"
        metadata = {
            "pane_role": role,
            "solid_color": pane.background_color.value,
        }

    return Track(
        name=pane.background_track_name,
        kind="video",
        role=role,
        clips=(
            MediaClip(
                id=f"{pane.track_prefix}_background",
                src=background_src,
                duration=pane.duration,
                volume=0.0,
                fit="contain",
                crop=pane.background_crop,
                transform=placement,
                metadata=metadata,
            ),
        ),
    )


@dataclass(frozen=True)
class TextPane:
    """文字分区：背景板 + 一个或多个独立剪映原生文字轨。"""

    blocks: tuple[TextBlock, ...]
    duration: float
    background_source: str | None = None
    background_color: Color = Color("#000000")
    background_crop: VideoCrop | None = None
    background_track_name: str = "文字背景板"
    track_prefix: str = "text_pane"

    def __post_init__(self) -> None:
        if isinstance(self.background_color, str):
            object.__setattr__(self, "background_color", Color(self.background_color))
        if not self.blocks:
            raise ValueError("TextPane 至少需要一个 TextBlock")
        if self.duration <= 0:
            raise ValueError("TextPane duration must be positive")
        if not self.track_prefix:
            raise ValueError("TextPane track_prefix is required")

    def build_tracks(
        self,
        *,
        role: str,
        placement: ClipTransform,
    ) -> tuple[Track, ...]:
        background = _build_pane_background(
            self,
            role=role,
            placement=placement,
        )

        text_tracks = []
        for index, block in enumerate(self.blocks, start=1):
            style = replace(
                block.style,
                transform_x=placement.x + block.style.transform_x,
                transform_y=placement.y + block.style.transform_y,
            )
            text_tracks.append(
                Track(
                    name=f"{self.track_prefix}-{block.id or index}",
                    kind="text",
                    role=f"{role}_text",
                    clips=(
                        TextCue(
                            id=f"{self.track_prefix}:{block.id or index}",
                            text=block.text,
                            start=0.0,
                            end=self.duration,
                            style=style,
                            role=role,
                        ),
                    ),
                )
            )
        return (background, *text_tracks)


@dataclass(frozen=True)
class TranscriptPane:
    """口播文字分区：背景板 + 一条包含多个按时间排列片段的原生文字轨。"""

    cues: tuple[Cue, ...]
    style: TextStyle
    duration: float
    background_source: str | None = None
    background_color: Color = Color("#000000")
    background_crop: VideoCrop | None = None
    background_track_name: str = "文字背景板"
    track_name: str = "口播文字"
    track_prefix: str = "transcript_pane"

    def __post_init__(self) -> None:
        if isinstance(self.background_color, str):
            object.__setattr__(self, "background_color", Color(self.background_color))
        if not self.cues:
            raise ValueError("TranscriptPane 至少需要一条 Cue")
        if self.duration <= 0:
            raise ValueError("TranscriptPane duration must be positive")
        for cue in self.cues:
            if cue.end > self.duration + 1e-6:
                raise ValueError(
                    f"Transcript cue {cue.id} ends after pane duration: {cue.end}"
                )

    def build_tracks(
        self,
        *,
        role: str,
        placement: ClipTransform,
    ) -> tuple[Track, ...]:
        background = _build_pane_background(
            self,
            role=role,
            placement=placement,
        )
        style = replace(
            self.style,
            transform_x=placement.x + self.style.transform_x,
            transform_y=placement.y + self.style.transform_y,
        )
        text_track = Track(
            name=self.track_name,
            kind="text",
            role=f"{role}_transcript",
            clips=tuple(
                TextCue(
                    id=f"{self.track_prefix}:{cue.id}",
                    text=cue.text,
                    start=cue.start,
                    end=cue.end,
                    style=style,
                    role=role,
                    metadata={
                        **cue.metadata,
                        "source": "transcript",
                    },
                )
                for cue in self.cues
            ),
        )
        return (background, text_track)


SplitDirection = Literal["top-bottom", "left-right"]


@dataclass(frozen=True)
class SplitScreen:
    """两个媒体分区的通用二分屏组件。"""

    first: SplitPane | TextPane | TranscriptPane
    second: SplitPane | TextPane | TranscriptPane
    direction: SplitDirection = "top-bottom"
    ratio: tuple[float, float] = (0.5, 0.5)

    def __post_init__(self) -> None:
        if self.direction not in {"top-bottom", "left-right"}:
            raise ValueError(f"Unsupported split direction: {self.direction}")
        if len(self.ratio) != 2 or self.ratio != (0.5, 0.5):
            raise ValueError("当前 SplitScreen 只支持 50:50 等分")
        if not isinstance(self.first, (SplitPane, TextPane, TranscriptPane)):
            raise TypeError(
                "SplitScreen.first 必须是 SplitPane、TextPane 或 TranscriptPane"
            )
        if not isinstance(self.second, (SplitPane, TextPane, TranscriptPane)):
            raise TypeError(
                "SplitScreen.second 必须是 SplitPane、TextPane 或 TranscriptPane"
            )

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

    def _build_pane(
        self,
        pane: SplitPane | TextPane | TranscriptPane,
        *,
        role: str,
        placement: ClipTransform,
    ) -> tuple[Track, ...]:
        if isinstance(pane, SplitPane):
            tracks: list[Track] = [pane.build_track(role=role)]
            if pane.captions is not None:
                captions = pane.captions
                if self.direction == "top-bottom":
                    caption_y = placement.y - 0.34
                    max_width = min(captions.style.max_line_width, 0.86)
                else:
                    caption_y = -0.82
                    max_width = min(captions.style.max_line_width, 0.42)
                caption_style = replace(
                    captions.style,
                    transform_x=placement.x + captions.style.transform_x,
                    transform_y=caption_y + captions.style.transform_y,
                    max_line_width=max_width,
                )
                tracks.append(
                    Track(
                        name=captions.track_name,
                        kind="text",
                        role=f"{role}_captions",
                        clips=tuple(
                            TextCue(
                                id=f"{captions.track_prefix}:{cue.id}",
                                text=cue.text,
                                start=cue.start,
                                end=cue.end,
                                style=caption_style,
                                role=f"{role}_captions",
                                metadata={**cue.metadata, "source": "speech_captions"},
                            )
                            for cue in captions.cues
                        ),
                    )
                )
            return tuple(tracks)
        return pane.build_tracks(role=role, placement=placement)

    def build(self) -> tuple[Track, ...]:
        if self.direction == "top-bottom":
            first_role = "split_top"
            second_role = "split_bottom"
            first_placement = ClipTransform(y=0.5)
            second_placement = ClipTransform(y=-0.5)
        else:
            first_role = "split_left"
            second_role = "split_right"
            first_placement = ClipTransform(x=-0.5)
            second_placement = ClipTransform(x=0.5)
        second_tracks = self._build_pane(
            self.second,
            role=second_role,
            placement=second_placement,
        )
        first_tracks = self._build_pane(
            self.first,
            role=first_role,
            placement=first_placement,
        )
        # 第二分区先写入底层，第一分区后写入上层。
        return (*second_tracks, *first_tracks)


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
