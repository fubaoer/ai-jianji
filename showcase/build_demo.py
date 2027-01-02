from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import (  # noqa: E402
    FUYING,
    YANBO_THREE_COLOR,
    Canvas,
    FollowEndCard,
    KeywordCaption,
    build_broll_insert_timeline,
    build_chapter_title_timeline,
    build_color_preset_timeline,
    build_comparison_card_timeline,
    build_dialogue_captions_timeline,
    build_key_point_popup_timeline,
    build_keyword_captions_timeline,
    build_mask_shape_timeline,
    build_opening_hook_timeline,
    build_pip_timeline,
    build_progress_indicator_timeline,
    build_quote_card_timeline,
    build_speed_ramp_timeline,
    build_step_card_timeline,
    build_summary_card_timeline,
    build_transition_timeline,
    build_zoom_emphasis_timeline,
    compute_reframe,
    plan_from_transcript,
    select_cover_time,
)
from ai_jianji.compositions.audio_mix import build_bgm_sfx_timeline  # noqa: E402
from ai_jianji.compositions.privacy_mask import (  # noqa: E402
    FALLBACK_REASON,
    build_privacy_box_timeline,
)

CANVAS = Canvas(width=1080, height=1920, fps=30)
OUT_DIR = Path(__file__).resolve().parent


def serialize_timeline(timeline) -> dict:
    tracks = []
    for track in timeline.tracks:
        if track.kind == "text":
            clips = []
            for cue in track.clips:
                style = cue.style
                clips.append(
                    {
                        "text": cue.text,
                        "start": cue.start,
                        "end": cue.end,
                        "role": cue.role,
                        "style": {
                            "font": style.font,
                            "size": style.size,
                            "color": style.color.value,
                            "strokeColor": style.stroke.color.value,
                            "strokeWidth": style.stroke.width,
                            "x": style.transform_x,
                            "y": style.transform_y,
                            "align": style.align,
                            "bold": style.bold,
                            "maxLineWidth": style.max_line_width,
                            "autoWrapping": style.auto_wrapping,
                        },
                    }
                )
            tracks.append(
                {"kind": "text", "name": track.name, "role": track.role, "clips": clips}
            )
        elif track.kind == "video":
            clips = []
            for clip in track.clips:
                src = str(clip.src)
                payload = clip.to_dict()
                clips.append(
                    {
                        "kind": "solid" if src.startswith("solid:") else "media",
                        "src": src,
                        "start": clip.start,
                        "duration": clip.duration,
                        "sourceStart": clip.source_start,
                        "speed": clip.speed,
                        "volume": clip.volume,
                        "transform": payload["transform"] or {},
                        "mask": payload["mask"],
                        "filter": payload["filter"],
                        "transition": payload["transition"],
                        "keyframes": payload["keyframes"],
                        "metadata": clip.metadata,
                    }
                )
            tracks.append(
                {"kind": "video", "name": track.name, "role": track.role, "clips": clips}
            )
        elif track.kind == "audio":
            clips = []
            for clip in track.clips:
                payload = clip.to_dict()
                clips.append(
                    {
                        "kind": "audio",
                        "src": str(clip.src),
                        "start": clip.start,
                        "duration": clip.duration,
                        "volume": clip.volume,
                        "fadeIn": clip.fade_in,
                        "fadeOut": clip.fade_out,
                        "keyframes": payload["keyframes"],
                    }
                )
            tracks.append(
                {"kind": "audio", "name": track.name, "role": track.role, "clips": clips}
            )
    return {
        "canvas": timeline.canvas.to_dict(),
        "duration": timeline.duration,
        "tracks": tracks,
        "metadata": timeline.metadata,
    }


def caption_demo() -> list[KeywordCaption]:
    return [
        KeywordCaption(
            id="1",
            text="有一位老师，整整努力了三年。",
            start=0.0,
            end=1.8,
            keyword="整整努力了三年",
            color_role="blue",
        ),
        KeywordCaption(
            id="2",
            text="但是他没有放弃，最后成了辅导老师。",
            start=1.9,
            end=3.6,
            keyword="辅导老师",
            color_role="yellow",
        ),
        KeywordCaption(
            id="3",
            text="坚持到底，终于拿到了结果。",
            start=3.7,
            end=5.8,
            keyword="拿到了结果",
            color_role="red",
        ),
    ]


def scene(
    scene_id: str,
    title: str,
    status: str,
    status_class: str,
    summary: str,
    *,
    kind: str = "timeline",
    timeline=None,
    payload: dict | None = None,
    notes: list[str] | None = None,
) -> dict:
    data = {
        "id": scene_id,
        "skill": scene_id,
        "title": title,
        "status": status,
        "statusClass": status_class,
        "summary": summary,
        "kind": kind,
        "notes": notes or [],
    }
    if timeline is not None:
        data.update(serialize_timeline(timeline))
        data["duration"] = timeline.duration
    if payload:
        data.update(payload)
    return data


def build_scenes() -> list[dict]:
    captions = caption_demo()
    scenes: list[dict] = []

    scenes.append(
        scene(
            "keyword-captions",
            "关键词字幕（烟波宋三色双轨）",
            "已实现",
            "ready",
            "正文白字黑边独立一轨，关键词在强调轨重复展示；亮蓝、朱红、暖黄三色按语义分类。",
            timeline=build_keyword_captions_timeline(
                source="demo://main",
                captions=captions,
                duration=6.0,
                theme=YANBO_THREE_COLOR,
                canvas=CANVAS,
            ),
            notes=["正文 size 12 / y=-0.82，强调词 size 14 / y=-0.58，无动画", "示例数据为演示文案，非真实成片"],
        )
    )
    scenes.append(
        scene(
            "fuying-captions",
            "扶鹰字幕主题",
            "已实现",
            "ready",
            "Arial 优先、缺失回退微软雅黑的双轨关键词字幕，三色强调与烟波宋一致。",
            timeline=build_keyword_captions_timeline(
                source="demo://main",
                captions=captions,
                duration=6.0,
                theme=FUYING,
                canvas=CANVAS,
                name="扶鹰关键词字幕",
            ),
            notes=["剪映内置字体无 Arial/微软雅黑，实际回退到经典雅黑并在报告中记录 font_fallback_used=true"],
        )
    )
    scenes.append(
        scene(
            "opening-hook",
            "开头钩子包装",
            "已实现",
            "ready",
            "前 3 秒叠加半透明遮罩 + 原生钩子标题、副标题与标签；原视频轨保持完整时长与原声。",
            timeline=build_opening_hook_timeline(
                "demo://main",
                6.0,
                hook="三秒学会剪辑",
                subhook="新手也能上手",
                tag="干货",
                hook_duration=3.0,
                scrim_alpha=0.42,
                canvas=CANVAS,
            ),
            notes=["只增加原生文字与遮罩图层，不剪原视频、不改原声"],
        )
    )
    scenes.append(
        scene(
            "summary-card",
            "静态摘要卡片",
            "已实现",
            "ready",
            "黑色背景板 + 原生标题、摘要与 2–4 条要点文字轨；文字不烘焙进背景图。",
            timeline=build_summary_card_timeline(
                "demo://main",
                6.0,
                title="三句话讲清楚",
                summary="口播节奏与字幕的核心方法",
                points=["先收紧停顿", "关键词单独强调", "结尾加关注片尾"],
                canvas=CANVAS,
            ),
            notes=["纯色底板由后端写入 Resources 图片素材，文字为独立原生文字轨"],
        )
    )
    scenes.append(
        scene(
            "quote-card",
            "金句 / 引用卡片",
            "已实现",
            "ready",
            "时间窗内展示金句底板 + 强调线 + 原生金句文字轨与出处轨。",
            timeline=build_quote_card_timeline(
                "demo://main",
                6.0,
                quote="坚持就是胜利",
                attribution="某位老师",
                start=0.6,
                end=5.6,
                position_y=0.0,
                canvas=CANVAS,
            ),
        )
    )
    scenes.append(
        scene(
            "key-point-popup",
            "重点弹窗（实验性）",
            "实验性",
            "partial",
            "圆角底板使用剪映原生矩形蒙版，文字为原生文字轨，并写入 uniform_scale 缩放关键帧做弹出。",
            timeline=build_key_point_popup_timeline(
                "demo://main",
                6.0,
                keyword="整整三年",
                label="数字",
                start=0.8,
                end=5.4,
                color_role="blue",
                position_x=0.0,
                position_y=0.22,
                pop=True,
                canvas=CANVAS,
            ),
            notes=["动画由 0.85→1.0 缩放关键帧近似展示；原生蒙版与关键帧需真实剪映确认"],
        )
    )
    scenes.append(
        scene(
            "chapter-title",
            "章节标题与栏目条",
            "已实现",
            "ready",
            "顶部常驻栏目条 + 按章节切换的原生章节标题与副标题轨。",
            timeline=build_chapter_title_timeline(
                "demo://main",
                6.0,
                [
                    {"start": 0.0, "end": 2.4, "title": "开场", "subtitle": "先抛问题"},
                    {"start": 2.4, "end": 4.4, "title": "方法"},
                    {"start": 4.4, "end": 6.0, "title": "结尾", "subtitle": "关注我"},
                ],
                canvas=CANVAS,
            ),
        )
    )
    scenes.append(
        scene(
            "comparison-card",
            "A/B 对比卡片",
            "已实现",
            "ready",
            "左右双栏对比：底板 + 左右标题（蓝/红）+ 要点多行文字块 + 中间 VS 标识。",
            timeline=build_comparison_card_timeline(
                "demo://main",
                6.0,
                left_title="之前",
                left_items=["没有字幕", "节奏拖沓", "重点不突出"],
                right_title="之后",
                right_items=["双轨字幕", "节奏紧凑", "有重点弹窗"],
                canvas=CANVAS,
            ),
        )
    )
    scenes.append(
        scene(
            "step-card",
            "步骤清单卡片",
            "已实现",
            "ready",
            "每步独立行底板 + 编号标题与说明原生文字轨，可带卡片标题。",
            timeline=build_step_card_timeline(
                "demo://main",
                6.0,
                steps=[("写脚本", "先定主题"), ("拍素材", "注意收音"), ("加字幕", "双轨强调")],
                title="三步搞定",
                canvas=CANVAS,
            ),
        )
    )
    scenes.append(
        scene(
            "progress-indicator",
            "进度指示条",
            "已实现",
            "ready",
            "底条 + 填充条（原生纯色图层）+ 进度标签文字轨，支持静态进度与章节分段进度。",
            timeline=build_progress_indicator_timeline(
                "demo://main",
                6.0,
                progress=0.65,
                label="已完成 65%",
                canvas=CANVAS,
            ),
        )
    )
    scenes.append(
        scene(
            "dialogue-captions",
            "双人对话字幕",
            "已实现",
            "ready",
            "按说话人分两条原生文字轨：A 左下白色、B 右下暖黄，左右或上下分区显示。",
            timeline=build_dialogue_captions_timeline(
                "demo://main",
                6.0,
                {
                    "segments": [
                        {"id": "a1", "start": 0.0, "end": 1.6, "text": "你先说，这个方案怎么样？", "speaker": "A"},
                        {"id": "b1", "start": 1.8, "end": 3.4, "text": "我觉得节奏还可以更快。", "speaker": "B"},
                        {"id": "a2", "start": 3.6, "end": 5.4, "text": "那就先收紧停顿。", "speaker": "A"},
                    ]
                },
                layout="left-right",
                canvas=CANVAS,
            ),
        )
    )
    scenes.append(
        scene(
            "picture-in-picture",
            "画中画（实验性）",
            "实验性",
            "partial",
            "主视频保持原样，小窗写入原生位置、缩放、圆角矩形蒙版与独立音量（静音）。",
            timeline=build_pip_timeline(
                "demo://main",
                6.0,
                "demo://overlay",
                start=0.6,
                end=5.4,
                x=0.48,
                y=-0.5,
                width=0.44,
                mask="rounded",
                corner_radius=24.0,
                volume=0.0,
                canvas=CANVAS,
            ),
            notes=["圆角蒙版与叠放效果需真实剪映确认；示例小窗为示意画面"],
        )
    )
    scenes.append(
        scene(
            "broll-insert",
            "补充画面插入",
            "已实现",
            "ready",
            "主口播轨完整保留、原声不变，B-roll 在独立上层轨道按时间窗出现（默认静音）。",
            timeline=build_broll_insert_timeline(
                "demo://main",
                6.0,
                [
                    {"src": "demo://broll1", "start": 1.8, "end": 3.6},
                    {"src": "demo://broll2", "start": 4.2, "end": 5.4},
                ],
                canvas=CANVAS,
            ),
        )
    )
    scenes.append(
        scene(
            "zoom-emphasis",
            "原生缩放强调（实验性）",
            "实验性",
            "partial",
            "在关键词/数字/结论时间窗写入 uniform_scale 与位置关键帧推近，其余段保持原样。",
            timeline=build_zoom_emphasis_timeline(
                "demo://main",
                6.0,
                [
                    {"start": 1.0, "end": 2.8, "scale": 1.16, "x": 0.04},
                    {"start": 3.6, "end": 5.2, "scale": 1.12, "y": 0.03},
                ],
                canvas=CANVAS,
            ),
            notes=["预览用关键帧近似模拟推近；真实关键帧已写入草稿 common_keyframes"],
        )
    )
    scenes.append(
        scene(
            "transition",
            "原生转场（实验性）",
            "实验性",
            "partial",
            "按切点分段并在段末写原生转场（此处为叠化），最后一段不加。",
            timeline=build_transition_timeline(
                "demo://main",
                6.0,
                cuts=[2.0, 4.0],
                transition_type="dissolve",
                transition_duration=0.6,
                canvas=CANVAS,
            ),
            notes=["预览以两段示意画面叠化近似展示转场；原生转场需真实剪映确认"],
        )
    )

    # 特殊可视化场景
    plan = plan_from_transcript(
        "demo://main",
        8.0,
        {
            "segments": [
                {"id": "s1", "start": 0.0, "end": 1.2, "text": "今天讲三个剪辑技巧。"},
                {"id": "s2", "start": 1.3, "end": 1.6, "text": "嗯，那个。"},
                {"id": "s3", "start": 1.8, "end": 2.1, "text": "第一步"},
                {"id": "s4", "start": 2.2, "end": 3.6, "text": "第一步先收紧停顿。"},
                {"id": "s5", "start": 4.8, "end": 6.0, "text": "第二步，关键词单独强调。"},
                {"id": "s6", "start": 6.1, "end": 7.0, "text": "第三步，结尾加关注片尾。"},
            ]
        },
    )
    scenes.append(
        scene(
            "pause-tightening",
            "口播停顿收紧",
            "已实现",
            "ready",
            "检测停顿、换气、整句口癖和重复开头，默认每处保留约 0.2 秒自然停顿，输出切点与 source range plan。",
            kind="special",
            payload={"special": "pause", "plan": plan.to_dict(), "duration": 8.0},
            notes=["示意：整句口癖、重复开头前一句被删，停顿只保留 0.2s，不吞字"],
        )
    )

    speed_timeline = build_speed_ramp_timeline(
        "demo://main",
        6.0,
        [(1.0, 2.5, 2.0), (2.5, 4.0, 0.5)],
        canvas=CANVAS,
    )
    scenes.append(
        scene(
            "speed-ramp",
            "原生变速（实验性）",
            "实验性",
            "partial",
            "局部加速/慢放：切段写入原生 speed，普通段 1.0 倍；不预渲染。",
            kind="special",
            payload={
                "special": "speed",
                "sourceDuration": 6.0,
                "outputDuration": speed_timeline.duration,
                "segments": [
                    {
                        "id": clip.id,
                        "sourceStart": clip.source_start,
                        "sourceEnd": round(clip.source_start + clip.duration * clip.speed, 3),
                        "speed": clip.speed,
                        "targetStart": clip.start,
                        "targetDuration": clip.duration,
                    }
                    for clip in speed_timeline.tracks[0].clips
                ],
            },
            notes=["示意：2.5-4.0s 慢放 0.5 倍；变速后音调需真实剪映确认"],
        )
    )

    reframe = compute_reframe(1920, 1080, 1080, 1920, focus_x=0.42, focus_y=0.45, zoom=1.2)
    scenes.append(
        scene(
            "auto-reframe",
            "原生裁剪聚焦",
            "已实现",
            "ready",
            "按目标画布比例、焦点与 zoom 计算原生 crop，保留原素材与可继续调整的裁剪范围。",
            kind="special",
            payload={
                "special": "reframe",
                "sourceSize": [1920, 1080],
                "canvasSize": [1080, 1920],
                "focus": [0.42, 0.45],
                "zoom": 1.2,
                "crop": reframe.crop.to_dict(),
            },
            notes=["示意：横屏 16:9 → 竖屏 9:16，焦点 (0.42, 0.45)，zoom 1.2"],
        )
    )

    color_timeline = build_color_preset_timeline("demo://main", 6.0, preset="warm", canvas=CANVAS)
    scenes.append(
        scene(
            "color-preset",
            "原生调色预设（实验性）",
            "实验性",
            "partial",
            "常用原生滤镜预设：自然/通透/暖色/对比增强/电影感/黑白，写入原生 FilterType 与强度。",
            timeline=color_timeline,
            payload={
                "special": "color",
                "preset": "warm",
                "presetName": "暖色",
                "filterType": color_timeline.metadata["filter_type"],
                "intensity": color_timeline.metadata["intensity"],
            },
            notes=["预览用 CSS 滤镜近似展示；原生滤镜观感需真实剪映确认"],
        )
    )

    mask_timeline = build_mask_shape_timeline(
        "demo://main", 6.0, mask_type="圆形", size=0.6, feather=12.0, canvas=CANVAS
    )
    scenes.append(
        scene(
            "mask-shape",
            "原生形状蒙版（实验性）",
            "实验性",
            "partial",
            "矩形/圆形/线性等剪映原生蒙版与局部显示，写入原生 mask 字段。",
            timeline=mask_timeline,
            payload={
                "special": "mask",
                "maskType": mask_timeline.metadata["mask_type"],
                "mask": mask_timeline.metadata["mask"],
            },
            notes=["预览以圆形蒙版近似展示；羽化与边缘需真实剪映确认"],
        )
    )

    privacy_timeline = build_privacy_box_timeline(
        "demo://main",
        6.0,
        [{"x": 0.34, "y": 0.18, "w": 0.32, "h": 0.22}],
        canvas=CANVAS,
    )
    scenes.append(
        scene(
            "privacy-mask",
            "隐私打码（回退能力）",
            "实验性",
            "partial",
            "公开预览人脸打码：mosaic 用本地 FFmpeg 像素化生成不可逆预览文件；box 为草稿可编辑遮挡块。",
            kind="special",
            payload={
                "special": "privacy",
                "boxes": [{"x": 0.34, "y": 0.18, "w": 0.32, "h": 0.22}],
                "blockSize": 18,
                "fallbackReason": FALLBACK_REASON,
                "boxTimeline": serialize_timeline(privacy_timeline),
            },
            notes=["示例画面为无脸示意图；真实素材需逐处给框并确认 fallback_reason"],
        )
    )

    bgm_timeline = build_bgm_sfx_timeline(
        "demo://main",
        6.0,
        bgm="demo://bgm.wav",
        bgm_volume=0.25,
        bgm_fade_in=0.6,
        bgm_fade_out=0.8,
        duck_ranges=[(0.8, 2.0), (2.4, 3.8), (4.2, 5.2)],
        duck_level=0.35,
        sfx=[
            {"src": "demo://sfx1.wav", "start": 0.4, "duration": 0.6, "volume": 0.8},
            {"src": "demo://sfx2.wav", "start": 4.9, "duration": 0.6, "volume": 0.7},
        ],
        canvas=CANVAS,
    )
    bgm_track = next(track for track in bgm_timeline.tracks if track.name == "背景音乐")
    scenes.append(
        scene(
            "bgm-sfx",
            "BGM 与音效",
            "已实现",
            "ready",
            "独立原生音频轨：BGM 淡入淡出，按口播区间用音量关键帧自动压低，音效各自独立轨道。",
            kind="special",
            payload={
                "special": "audio",
                "duration": 6.0,
                "bgmVolume": bgm_timeline.metadata["bgm_volume"],
                "duckLevel": bgm_timeline.metadata["duck_level"],
                "duckRanges": bgm_timeline.metadata["duck_ranges"],
                "fadeIn": bgm_timeline.metadata["bgm_fade_in"],
                "fadeOut": bgm_timeline.metadata["bgm_fade_out"],
                "keyframes": [k.to_dict() for k in bgm_track.clips[0].keyframes],
                "sfx": [
                    {"start": clip.start, "duration": clip.duration, "volume": clip.volume}
                    for track in bgm_timeline.tracks
                    if track.name.startswith("音效")
                    for clip in track.clips
                ],
            },
            notes=["示意：口播区间 BGM 降到 0.25×0.35≈0.0875，间隙恢复 0.25"],
        )
    )

    card = FollowEndCard(avatar_image="demo://avatar", duration=1.3)
    scenes.append(
        scene(
            "follow-end-card",
            "关注引导片尾",
            "已实现",
            "ready",
            "模板封装为操作 Skill：头像、两行文案、颜色、时长参数化，Pillow + ffmpeg 渲染 mp4。",
            kind="special",
            payload={"special": "endcard", "card": card.to_dict(), "duration": card.duration},
            notes=["非剪映原生草稿；示例头像为示意图形"],
        )
    )

    cover_time, cover_method = select_cover_time(8.0, scene_times=(1.5, 2.2, 5.0))
    scenes.append(
        scene(
            "auto-cover",
            "自动封面",
            "已实现",
            "ready",
            "显式时间 / 场景切点（靠近 25% 处）/ 兜底选帧，本地 ffmpeg 抽一帧生成封面。",
            kind="special",
            payload={
                "special": "cover",
                "duration": 8.0,
                "selectedTime": cover_time,
                "method": cover_method,
                "sceneTimes": [1.5, 2.2, 5.0],
            },
            notes=["示意：场景切点 1.5/2.2/5.0s，自动选中 2.2s（最接近 25% 处）"],
        )
    )
    return scenes


def main() -> int:
    scenes = build_scenes()
    scenes_json = json.dumps(scenes, ensure_ascii=False)
    (OUT_DIR / "scenes.json").write_text(scenes_json, encoding="utf-8")
    (OUT_DIR / "scenes.js").write_text(
        "window.DEMO_SCENES = " + scenes_json + ";\n", encoding="utf-8"
    )
    template_path = OUT_DIR / "template.html"
    if template_path.exists():
        html = template_path.read_text(encoding="utf-8")
        html = html.replace("__SCENES_JSON__", scenes_json)
        (OUT_DIR / "index.html").write_text(html, encoding="utf-8")
        print(f"wrote index.html with {len(scenes)} scenes")
    else:
        print(f"wrote scenes.json with {len(scenes)} scenes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
