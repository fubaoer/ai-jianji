from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .core import TextCue, Timeline


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str
    severity: str = "error"
    track: str | None = None
    cue_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "severity": self.severity,
            "track": self.track,
            "cue_id": self.cue_id,
        }


@dataclass
class ValidationReport:
    ok: bool
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "errors": [issue.to_dict() for issue in self.errors],
            "warnings": [issue.to_dict() for issue in self.warnings],
        }


class TimelineValidator:
    def __init__(self, *, max_emphasis_colors: int = 3):
        self.max_emphasis_colors = max_emphasis_colors

    def validate(self, timeline: Timeline) -> ValidationReport:
        issues: list[ValidationIssue] = []

        if timeline.duration <= 0:
            issues.append(
                ValidationIssue("duration.invalid", "Timeline duration must be positive")
            )

        canvas = timeline.canvas
        safe = timeline.safe_area
        if safe.left + safe.right >= canvas.width:
            issues.append(
                ValidationIssue("safe_area.width", "Safe area leaves no usable width")
            )
        if safe.top + safe.bottom >= canvas.height:
            issues.append(
                ValidationIssue("safe_area.height", "Safe area leaves no usable height")
            )

        media_names: set[str] = set()
        emphasis_colors: set[str] = set()
        body_y: set[float] = set()
        emphasis_y: set[float] = set()

        for track in timeline.tracks:
            if track.name in media_names:
                issues.append(
                    ValidationIssue(
                        "track.duplicate",
                        f"Duplicate track name: {track.name}",
                        track=track.name,
                    )
                )
            media_names.add(track.name)

            previous_end: float | None = None
            for cue in sorted(track.clips, key=lambda item: item.start):  # type: ignore[attr-defined]
                start = float(cue.start)
                end = (
                    float(cue.end)
                    if isinstance(cue, TextCue)
                    else start + float(cue.duration or (timeline.duration - start))
                )
                clip_id = getattr(cue, "id", None)

                if start < 0:
                    issues.append(
                        ValidationIssue(
                            "clip.start",
                            f"Clip starts before zero: {start}",
                            track=track.name,
                            cue_id=clip_id,
                        )
                    )
                if end > timeline.duration + 1e-6:
                    issues.append(
                        ValidationIssue(
                            "clip.end",
                            f"Clip ends after timeline duration: {end}",
                            track=track.name,
                            cue_id=clip_id,
                        )
                    )
                if end <= start:
                    issues.append(
                        ValidationIssue(
                            "clip.duration",
                            f"Clip must end after it starts: {start}-{end}",
                            track=track.name,
                            cue_id=clip_id,
                        )
                    )
                if previous_end is not None and start < previous_end - 1e-6:
                    issues.append(
                        ValidationIssue(
                            "timeline.overlap",
                            f"Overlapping cues on track {track.name}: {previous_end} > {start}",
                            track=track.name,
                            cue_id=clip_id,
                        )
                    )
                previous_end = max(previous_end or 0.0, end)

                if not isinstance(cue, TextCue):
                    continue

                style = cue.style
                if not -1.0 <= style.transform_x <= 1.0:
                    issues.append(
                        ValidationIssue(
                            "text.transform_x",
                            f"Text transform_x outside [-1, 1]: {style.transform_x}",
                            track=track.name,
                            cue_id=cue.id,
                        )
                    )
                if not -1.0 <= style.transform_y <= 1.0:
                    issues.append(
                        ValidationIssue(
                            "text.transform_y",
                            f"Text transform_y outside [-1, 1]: {style.transform_y}",
                            track=track.name,
                            cue_id=cue.id,
                        )
                    )

                if track.role == "emphasis":
                    emphasis_colors.add(style.color.value)
                    emphasis_y.add(round(style.transform_y, 4))
                elif track.role == "body":
                    body_y.add(round(style.transform_y, 4))

        limit = min(
            self.max_emphasis_colors,
            int(timeline.metadata.get("max_emphasis_colors", self.max_emphasis_colors)),
        )
        if len(emphasis_colors) > limit:
            issues.append(
                ValidationIssue(
                    "emphasis.colors",
                    f"Emphasis track uses {len(emphasis_colors)} colors; limit is {limit}",
                    track="强调词",
                )
            )

        if body_y and emphasis_y:
            min_gap = min(
                abs(body_pos - emphasis_pos)
                for body_pos in body_y
                for emphasis_pos in emphasis_y
            )
            if min_gap < 0.12:
                issues.append(
                    ValidationIssue(
                        "text.vertical_separation",
                        f"Body and emphasis tracks are only {min_gap:.2f} apart",
                        severity="warning",
                    )
                )

        return ValidationReport(
            ok=not any(issue.severity == "error" for issue in issues),
            issues=issues,
        )
