from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from .core import MediaClip, TextCue, Timeline


def seconds_to_us(seconds: float) -> int:
    return int(round(seconds * 1_000_000))


@dataclass(frozen=True)
class JianyingOperation:
    kind: str
    payload: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "payload": self.payload}


@dataclass(frozen=True)
class JianyingPlan:
    project_name: str
    canvas: dict[str, Any]
    operations: tuple[JianyingOperation, ...]
    schema_version: str = "ai-jianji/jianying-plan@1"

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "project_name": self.project_name,
            "canvas": self.canvas,
            "operations": [operation.to_dict() for operation in self.operations],
        }


class JianyingBackend(Protocol):
    def create_project(self, payload: dict[str, Any]) -> Any: ...

    def add_video(self, payload: dict[str, Any]) -> Any: ...

    def add_audio(self, payload: dict[str, Any]) -> Any: ...

    def add_text(self, payload: dict[str, Any]) -> Any: ...

    def save(self, payload: dict[str, Any]) -> dict[str, Any]: ...


def to_jianying_plan(
    timeline: Timeline,
    *,
    project_name: str | None = None,
    overwrite: bool = False,
) -> JianyingPlan:
    name = project_name or timeline.name
    operations: list[JianyingOperation] = [
        JianyingOperation(
            "create_project",
            {
                "name": name,
                "width": timeline.canvas.width,
                "height": timeline.canvas.height,
                "fps": timeline.canvas.fps,
                "overwrite": overwrite,
            },
        )
    ]

    for track in timeline.tracks:
        if track.kind in {"video", "audio"}:
            for clip in track.clips:
                if not isinstance(clip, MediaClip):
                    continue
                operations.append(
                    JianyingOperation(
                        f"add_{track.kind}",
                        {
                            "track_name": track.name,
                            "track_role": track.role,
                            "clip_id": clip.id,
                            "src": clip.src,
                            "start_time_us": seconds_to_us(clip.start),
                            "source_start_time_us": seconds_to_us(clip.source_start),
                            "duration_us": (
                                seconds_to_us(clip.duration)
                                if clip.duration is not None
                                else None
                            ),
                            "speed": clip.speed,
                            "fade_in_us": seconds_to_us(clip.fade_in),
                            "fade_out_us": seconds_to_us(clip.fade_out),
                            "keyframes": [
                                {
                                    "property": item.property,
                                    "time_offset_us": seconds_to_us(item.time_offset),
                                    "value": item.value,
                                }
                                for item in clip.keyframes
                            ],
                            "mask": (
                                clip.mask.to_dict()
                                if clip.mask is not None
                                else None
                            ),
                            "transition": (
                                clip.transition.to_dict()
                                if clip.transition is not None
                                else None
                            ),
                            "filter": (
                                clip.filter.to_dict()
                                if clip.filter is not None
                                else None
                            ),
                            "volume": clip.volume,
                            "fit": clip.fit,
                            "crop": clip.crop.to_dict() if clip.crop else None,
                            "transform": (
                                clip.transform.to_dict() if clip.transform else None
                            ),
                            "metadata": clip.metadata,
                        },
                    )
                )
        elif track.kind == "text":
            for clip in track.clips:
                if not isinstance(clip, TextCue):
                    continue
                start_us = seconds_to_us(clip.start)
                duration_us = seconds_to_us(clip.end) - start_us
                operations.append(
                    JianyingOperation(
                        "add_text",
                        {
                            "track_name": track.name,
                            "track_role": track.role,
                            "text": clip.text,
                            "start_time_us": start_us,
                            "duration_us": duration_us,
                            "style": clip.style.to_dict(),
                            "metadata": clip.metadata,
                        },
                    )
                )

    operations.append(
        JianyingOperation(
            "save",
            {
                "project_name": name,
                "duration_us": seconds_to_us(timeline.duration),
            },
        )
    )
    return JianyingPlan(
        project_name=name,
        canvas=timeline.canvas.to_dict(),
        operations=tuple(operations),
    )


def execute_jianying_plan(
    plan: JianyingPlan,
    backend: JianyingBackend,
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for operation in plan.operations:
        if operation.kind == "create_project":
            result["project"] = backend.create_project(operation.payload)
        elif operation.kind == "add_video":
            backend.add_video(operation.payload)
        elif operation.kind == "add_audio":
            backend.add_audio(operation.payload)
        elif operation.kind == "add_text":
            backend.add_text(operation.payload)
        elif operation.kind == "save":
            result["saved"] = backend.save(operation.payload)
        else:
            raise ValueError(f"Unsupported Jianying operation: {operation.kind}")
    return result
