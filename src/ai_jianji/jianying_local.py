from __future__ import annotations

import json
import shutil
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable


class JianyingBackendError(RuntimeError):
    """剪映本地后端无法安全完成操作。"""


class JianyingDependencyError(JianyingBackendError):
    """缺少写入剪映草稿所需的可选依赖。"""


class JianyingProcessRunningError(JianyingBackendError):
    """剪映正在运行，此时不直接修改磁盘上的草稿。"""


class JianyingDraftFormatError(JianyingBackendError):
    """目标不是当前后端可以安全处理的明文剪映草稿。"""


def _decode_process_output(raw: bytes | str | None) -> str:
    if raw is None:
        return ""
    if isinstance(raw, str):
        return raw
    for encoding in ("utf-8", "gbk"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def is_jianying_process_running(process_name: str = "JianyingPro") -> bool:
    executable = f"{process_name}.exe"
    if sys.platform == "win32":
        try:
            result = subprocess.run(
                ["tasklist", "/FI", f"IMAGENAME eq {executable}", "/NH"],
                capture_output=True,
                timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            return False
        return executable.lower() in _decode_process_output(result.stdout).lower()

    try:
        result = subprocess.run(
            ["pgrep", "-x", process_name],
            capture_output=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


def _load_pyjianyingdraft():
    try:
        import pyJianYingDraft as draft
    except ImportError as exc:
        raise JianyingDependencyError(
            "写入剪映草稿需要安装可选依赖：pip install -e \".[jianying]\""
        ) from exc
    return draft


def probe_video_duration(source: str | Path) -> float:
    """读取本地视频时长，单位为秒。"""
    path = Path(source).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"视频素材不存在：{path}")
    draft = _load_pyjianyingdraft()
    material = draft.VideoMaterial(str(path))
    if getattr(material, "material_type", None) == "photo":
        raise ValueError(f"这是图片素材，不是视频：{path}")
    duration_us = int(getattr(material, "duration", 0))
    if duration_us <= 0:
        raise JianyingBackendError(f"无法读取视频时长：{path}")
    return duration_us / 1_000_000


def _validate_draft_name(name: str) -> str:
    invalid = '<>:"/\\|?*'
    if (
        not name
        or name.strip() != name
        or name in {".", ".."}
        or any(character in invalid for character in name)
        or any(ord(character) < 32 for character in name)
    ):
        raise ValueError(f"Invalid Jianying draft name: {name!r}")
    return name


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise JianyingDraftFormatError(
            f"无法读取明文剪映草稿：{path}"
        ) from exc
    if not isinstance(data, dict):
        raise JianyingDraftFormatError(f"剪映草稿根节点不是 JSON 对象：{path}")
    return data


def _hex_to_rgb(value: str) -> tuple[float, float, float]:
    raw = value.lstrip("#")
    if len(raw) != 6:
        raise ValueError(f"Invalid RGB hex color: {value!r}")
    return tuple(int(raw[index:index + 2], 16) / 255.0 for index in (0, 2, 4))


def _rewrite_paths(value: Any, source: str, target: str) -> Any:
    if isinstance(value, str):
        return value.replace(source, target)
    if isinstance(value, list):
        return [_rewrite_paths(item, source, target) for item in value]
    if isinstance(value, dict):
        return {
            key: _rewrite_paths(item, source, target)
            for key, item in value.items()
        }
    return value


class LocalJianyingBackend:
    """通过本机明文草稿写入剪映原生视频、图片和文字轨的本地后端。

    写入前必须关闭剪映；替换专用测试草稿时会先保留备份，再以同盘改名的方式
    提交，避免留下半成品。
    """

    def __init__(
        self,
        drafts_root: str | Path,
        *,
        allow_replace: bool = False,
        allow_encrypted_replace: bool = False,
        backup_root: str | Path | None = None,
        process_checker: Callable[[], bool] | None = None,
    ) -> None:
        self.drafts_root = Path(drafts_root).expanduser().resolve()
        if not self.drafts_root.is_dir():
            raise FileNotFoundError(f"剪映草稿根目录不存在：{self.drafts_root}")
        self.allow_replace = allow_replace
        self.allow_encrypted_replace = allow_encrypted_replace
        self.backup_root = Path(
            backup_root
            or (self.drafts_root.parent / ".ai-jianji-backups")
        ).expanduser().resolve()
        self._process_checker = process_checker or is_jianying_process_running
        self._script = None
        self._staging_root: Path | None = None
        self._staging_project: Path | None = None
        self._target_path: Path | None = None
        self._project_name: str | None = None
        self._existing_target_meta: dict[str, Any] | None = None
        self._video_tracks: set[str] = set()
        self._text_tracks: set[str] = set()
        self._canvas_width = 0
        self._canvas_height = 0
        self._written_operations: list[dict[str, Any]] = []

    def _assert_can_write(self) -> None:
        if self._process_checker():
            raise JianyingProcessRunningError(
                "检测到剪映正在运行。请先完全退出剪映，再重新执行写入。"
            )

    def _require_script(self):
        if self._script is None:
            raise JianyingBackendError("尚未调用 create_project")
        return self._script

    def create_project(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self._script is not None:
            raise JianyingBackendError("当前后端实例已经包含一个草稿")

        self._assert_can_write()
        draft = _load_pyjianyingdraft()

        project_name = _validate_draft_name(str(payload["name"]))
        target_path = self.drafts_root / project_name
        wants_replace = bool(payload.get("overwrite", False))
        existing_target_meta = None
        if target_path.exists():
            if not (self.allow_replace and wants_replace):
                raise FileExistsError(
                    f"剪映草稿已存在：{target_path}。"
                    "如需更新专用测试草稿，请同时启用 allow_replace 和 overwrite。"
                )
            try:
                _read_json(target_path / "draft_content.json")
            except JianyingDraftFormatError:
                if not self.allow_encrypted_replace:
                    raise JianyingDraftFormatError(
                        "目标草稿已被新版剪映加密。只有明确指定的专用测试草稿才能"
                        "在 allow_encrypted_replace=True 时整目录备份后替换。"
                    ) from None
            meta_path = target_path / "draft_meta_info.json"
            if meta_path.exists():
                try:
                    existing_target_meta = _read_json(meta_path)
                except JianyingDraftFormatError:
                    existing_target_meta = None

        staging_parent = self.drafts_root.parent / ".ai-jianji-staging"
        staging_parent.mkdir(parents=True, exist_ok=True)
        staging_root = staging_parent / uuid.uuid4().hex
        staging_root.mkdir(parents=True)

        folder = draft.DraftFolder(str(staging_root))
        script = folder.create_draft(
            project_name,
            int(payload["width"]),
            int(payload["height"]),
            fps=int(round(float(payload["fps"]))),
            allow_replace=False,
        )

        self._script = script
        self._staging_root = staging_root
        self._staging_project = staging_root / project_name
        self._target_path = target_path
        self._project_name = project_name
        self._existing_target_meta = existing_target_meta
        self._video_tracks = set()
        self._text_tracks = set()
        self._canvas_width = int(payload["width"])
        self._canvas_height = int(payload["height"])
        self._written_operations = []
        return {
            "project_name": project_name,
            "target_path": str(target_path),
            "staging_path": str(self._staging_project),
        }

    def _materialize_solid_background(
        self,
        payload: dict[str, Any],
    ) -> Path:
        assert self._staging_project is not None
        try:
            from PIL import Image
        except ImportError as exc:
            raise JianyingDependencyError(
                "生成纯色背景板需要 Pillow：pip install -e \".[jianying]\""
            ) from exc

        metadata = payload.get("metadata") or {}
        color = str(metadata.get("solid_color") or "#000000")
        role = str(payload.get("track_role") or "")
        if role in {"split_top", "split_bottom"}:
            width = self._canvas_width
            height = max(1, self._canvas_height // 2)
        elif role in {"split_left", "split_right"}:
            width = max(1, self._canvas_width // 2)
            height = self._canvas_height
        else:
            width = self._canvas_width
            height = self._canvas_height

        raw_id = str(payload.get("clip_id") or uuid.uuid4().hex)
        safe_id = "".join(
            character if character.isalnum() or character in "-_" else "_"
            for character in raw_id
        )
        target_dir = self._staging_project / "Resources" / "ai_jianji"
        target_dir.mkdir(parents=True, exist_ok=True)
        path = target_dir / f"solid_{safe_id}.png"
        Image.new("RGB", (width, height), color).save(path)
        return path

    def add_video(self, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_script()
        draft = _load_pyjianyingdraft()

        raw_source = str(payload["src"])
        if raw_source.startswith("solid:"):
            source = self._materialize_solid_background(payload)
        else:
            source = Path(raw_source).expanduser().resolve()
            if not source.is_file():
                raise FileNotFoundError(f"视频或图片素材不存在：{source}")

        track_name = str(payload["track_name"])
        start_us = int(payload.get("start_time_us") or 0)
        source_start_us = int(payload.get("source_start_time_us") or 0)
        requested_duration = payload.get("duration_us")
        duration_us = (
            int(requested_duration) if requested_duration is not None else None
        )
        if start_us < 0:
            raise ValueError("Video start time cannot be negative")
        if source_start_us < 0:
            raise ValueError("Video source start time cannot be negative")
        if duration_us is not None and duration_us <= 0:
            raise ValueError("Video duration must be positive")

        material = draft.VideoMaterial(str(source))
        material_duration_us = int(material.duration)
        available_duration_us = material_duration_us - source_start_us
        if available_duration_us <= 0:
            raise ValueError(
                "Video source start is beyond material duration: "
                f"{source_start_us} >= {material_duration_us}"
            )
        if duration_us is None:
            duration_us = available_duration_us
        requested_duration_us = duration_us
        duration_us = min(duration_us, available_duration_us)

        crop_payload = payload.get("crop")
        if crop_payload:
            material.crop_settings = draft.CropSettings(**crop_payload)

        transform = payload.get("transform") or {}
        clip_settings = draft.ClipSettings(
            alpha=float(transform.get("alpha", 1.0)),
            flip_horizontal=bool(transform.get("flip_horizontal", False)),
            flip_vertical=bool(transform.get("flip_vertical", False)),
            rotation=float(transform.get("rotation", 0.0)),
            scale_x=float(transform.get("scale_x", 1.0)),
            scale_y=float(transform.get("scale_y", 1.0)),
            transform_x=float(transform.get("x", 0.0)),
            transform_y=float(transform.get("y", 0.0)),
        )

        if track_name not in self._video_tracks:
            self._script.append_track(
                draft.TrackSpec(draft.TrackType.video, name=track_name)
            )
            self._video_tracks.add(track_name)

        target_range = draft.Timerange(start_us, duration_us)
        source_range = draft.Timerange(source_start_us, duration_us)
        segment = draft.VideoSegment(
            material,
            target_range,
            source_timerange=source_range,
            volume=float(payload.get("volume", 1.0)),
            clip_settings=clip_settings,
        )
        self._script.add_segment(segment, track_name)

        operation = {
            "kind": "add_video",
            "track_name": track_name,
            "clip_id": payload.get("clip_id"),
            "src": str(source),
            "requested_duration_us": requested_duration_us,
            "duration_us": duration_us,
            "duration_clamped": duration_us != requested_duration_us,
            "source_start_us": source_start_us,
            "material_duration_us": material_duration_us,
            "volume": float(payload.get("volume", 1.0)),
            "crop": crop_payload,
            "transform": transform,
            "material_id": material.material_id,
            "segment_id": segment.segment_id,
        }
        self._written_operations.append(operation)
        return operation

    def add_audio(self, payload: dict[str, Any]) -> Any:
        raise NotImplementedError("本地剪映后端暂未实现独立音频轨")

    def _resolve_font(self, draft: Any, font_name: str) -> Any:
        font = draft.FontType.__members__.get(font_name)
        if font is None:
            lowered = font_name.casefold()
            for name, member in draft.FontType.__members__.items():
                if name.casefold() == lowered:
                    font = member
                    break
        if font is None:
            raise JianyingBackendError(
                f"剪映内置字体中没有找到：{font_name!r}"
            )
        return font

    def add_text(self, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_script()
        draft = _load_pyjianyingdraft()

        track_name = str(payload["track_name"])
        start_us = int(payload.get("start_time_us") or 0)
        duration_us = int(payload.get("duration_us") or 0)
        if start_us < 0:
            raise ValueError("Text start time cannot be negative")
        if duration_us <= 0:
            raise ValueError("Text duration must be positive")

        style_payload = payload.get("style") or {}
        stroke_payload = style_payload.get("stroke") or {}
        font = self._resolve_font(
            draft,
            str(style_payload.get("font") or "烟波宋"),
        )
        style = draft.TextStyle(
            size=float(style_payload.get("size", 12.0)),
            bold=bool(style_payload.get("bold", False)),
            italic=bool(style_payload.get("italic", False)),
            color=_hex_to_rgb(str(style_payload.get("color") or "#FFFFFF")),
            align=int(style_payload.get("align", 1)),
            letter_spacing=int(
                round(float(style_payload.get("letter_spacing", 0.0)))
            ),
            line_spacing=int(
                round(float(style_payload.get("line_spacing", 0.0)))
            ),
            auto_wrapping=bool(style_payload.get("auto_wrapping", True)),
            max_line_width=float(style_payload.get("max_line_width", 0.86)),
        )
        border = draft.TextBorder(
            alpha=1.0,
            color=_hex_to_rgb(str(stroke_payload.get("color") or "#000000")),
            width=float(stroke_payload.get("width", 40.0)),
        )
        clip_settings = draft.ClipSettings(
            transform_x=float(style_payload.get("transform_x", 0.0)),
            transform_y=float(style_payload.get("transform_y", 0.0)),
        )

        if track_name not in self._text_tracks:
            self._script.append_track(
                draft.TrackSpec(draft.TrackType.text, name=track_name)
            )
            self._text_tracks.add(track_name)

        segment = draft.TextSegment(
            str(payload["text"]),
            draft.Timerange(start_us, duration_us),
            font=font,
            style=style,
            clip_settings=clip_settings,
            border=border,
        )
        self._script.add_segment(segment, track_name)

        operation = {
            "kind": "add_text",
            "track_name": track_name,
            "track_role": payload.get("track_role"),
            "text": str(payload["text"]),
            "duration_us": duration_us,
            "font": style_payload.get("font"),
            "segment_id": segment.segment_id,
        }
        self._written_operations.append(operation)
        return operation

    def _patch_draft_meta(
        self,
        content: dict[str, Any],
        *,
        existing_meta: dict[str, Any] | None,
    ) -> None:
        assert self._staging_project is not None
        assert self._target_path is not None
        assert self._project_name is not None

        meta_path = self._staging_project / "draft_meta_info.json"
        meta = _read_json(meta_path)
        if existing_meta:
            for key in ("draft_id", "tm_draft_create"):
                if key in existing_meta:
                    meta[key] = existing_meta[key]

        meta["draft_name"] = self._project_name
        meta["draft_fold_path"] = self._target_path.as_posix()
        meta["draft_root_path"] = self.drafts_root.as_posix()
        meta["draft_json_file"] = (
            self._target_path / "draft_content.json"
        ).as_posix()
        meta["tm_duration"] = int(content.get("duration", 0))
        meta_path.write_text(
            json.dumps(meta, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    def save(self, payload: dict[str, Any]) -> dict[str, Any]:
        script = self._require_script()
        assert self._staging_project is not None
        assert self._staging_root is not None
        assert self._target_path is not None
        assert self._project_name is not None

        self._assert_can_write()
        script.save()

        content_path = self._staging_project / "draft_content.json"
        content = _read_json(content_path)
        staging_project = str(self._staging_project)
        target_project = str(self._target_path)
        content = _rewrite_paths(content, staging_project, target_project)
        content = _rewrite_paths(
            content,
            self._staging_project.as_posix(),
            self._target_path.as_posix(),
        )
        content_path.write_text(
            json.dumps(content, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )
        self._written_operations = _rewrite_paths(
            self._written_operations,
            staging_project,
            target_project,
        )
        self._written_operations = _rewrite_paths(
            self._written_operations,
            self._staging_project.as_posix(),
            self._target_path.as_posix(),
        )
        self._patch_draft_meta(
            content,
            existing_meta=self._existing_target_meta,
        )

        backup_path: Path | None = None
        if self._target_path.exists():
            self.backup_root.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            backup_path = (
                self.backup_root / f"{self._project_name}-{timestamp}"
            )
            self._target_path.rename(backup_path)
            try:
                self._staging_project.rename(self._target_path)
            except Exception:
                backup_path.rename(self._target_path)
                raise
        else:
            self._staging_project.rename(self._target_path)

        shutil.rmtree(self._staging_root, ignore_errors=True)
        result = {
            "project_name": self._project_name,
            "draft_path": str(self._target_path),
            "backup_path": str(backup_path) if backup_path else None,
            "duration_us": int(content.get("duration", 0)),
            "canvas": content.get("canvas_config"),
            "operations": list(self._written_operations),
            "requested_duration_us": payload.get("duration_us"),
        }
        self._script = None
        self._staging_root = None
        self._staging_project = None
        self._text_tracks = set()
        return result
