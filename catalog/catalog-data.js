window.AI_JIANJI_CATALOG = {
  "schema_version": "ai-jianji/catalog@1",
  "project": {
    "name": "AI剪辑",
    "tagline": "给 AI 用的剪辑库",
    "repository": "https://github.com/fubaoer/ai-jianji"
  },
  "updated": "2027-01-02",
  "components": [
    {
      "id": "auto-cover",
      "name": "自动封面",
      "category": "包装",
      "status": "ready",
      "summary": "从视频中选帧并生成封面图片：支持显式时间、本地 ffmpeg 场景检测自动挑切镜点（靠近 25% 处）与兜底 10% 位置，只抽一帧为 jpg/png/webp，不修改原视频。",
      "tags": [
        "封面",
        "选帧",
        "场景检测",
        "抽帧"
      ],
      "native_first": true,
      "skill": "../skills/auto-cover/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/auto-cover/preview.mp4",
        "webm": "assets/auto-cover/preview.webm",
        "poster": "assets/auto-cover/preview.png",
        "live": "showcase/index.html?focus=auto-cover"
      },
      "variants": [
        {
          "id": "explicit",
          "name": "显式时间",
          "status": "implemented",
          "description": "--time 指定秒数。"
        },
        {
          "id": "scene",
          "name": "场景切点选帧",
          "status": "implemented",
          "description": "ffmpeg scene 检测，取最接近 25% 处的切镜点。"
        },
        {
          "id": "fallback",
          "name": "兜底选帧",
          "status": "implemented",
          "description": "无切镜点取 10% 处，--no-scene-detect 可强制。"
        }
      ],
      "props": [
        {
          "name": "time",
          "type": "seconds",
          "default": "自动",
          "description": "显式选帧时间。"
        },
        {
          "name": "output",
          "type": "path",
          "default": "必填",
          "description": "封面输出 jpg/png/webp。"
        },
        {
          "name": "width",
          "type": "number",
          "default": "原始宽度",
          "description": "输出宽度，高度按比例。"
        },
        {
          "name": "scene_threshold",
          "type": "number",
          "default": "0.3",
          "description": "场景检测灵敏度。"
        }
      ],
      "ai_usage": "从这条视频里选帧生成封面：优先按场景切点自动挑最接近 25% 处的画面，也可用 --time 显式指定，输出 jpg/png 封面图。先 --dry-run 检查 selected_time 与 method，确认后再生成文件。",
      "examples": [
        "--output cover.jpg --dry-run，再实际生成。",
        "--time 1.5 --width 1080。"
      ],
      "notes": [
        "只抽帧，不叠加封面文字。",
        "不写入剪映草稿，不修改原视频。"
      ],
      "docs": "../skills/auto-cover/SKILL.md",
      "gallery": [
        {
          "src": "assets/auto-cover/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/auto-cover/manifest.json"
    },
    {
      "id": "auto-reframe",
      "name": "原生裁剪聚焦",
      "category": "画面强调",
      "status": "ready",
      "summary": "根据主体焦点位置与目标画布比例计算剪映原生裁剪区域，非破坏性写入 crop，保留原素材与可继续调整的裁剪范围。",
      "tags": [
        "裁剪",
        "聚焦",
        "重构",
        "原生裁剪",
        "非破坏性"
      ],
      "native_first": true,
      "skill": "../skills/auto-reframe/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/auto-reframe/preview.mp4",
        "webm": "assets/auto-reframe/preview.webm",
        "poster": "assets/auto-reframe/preview.png",
        "live": "showcase/index.html?focus=auto-reframe"
      },
      "variants": [
        {
          "id": "focus-zoom",
          "name": "焦点 + 推近",
          "status": "implemented",
          "description": "focus_x/focus_y 定位主体，zoom>=1 继续推近。"
        },
        {
          "id": "auto-size",
          "name": "自动探测尺寸",
          "status": "implemented",
          "description": "省略 --source-size 时用 VideoMaterial 读取尺寸。"
        }
      ],
      "props": [
        {
          "name": "focus_x / focus_y",
          "type": "number",
          "default": "0.5 / 0.5",
          "description": "主体焦点归一化位置 0-1。"
        },
        {
          "name": "zoom",
          "type": "number",
          "default": "1.0",
          "description": "铺满裁剪后的额外推近倍数。"
        },
        {
          "name": "source_size",
          "type": "WxH",
          "default": "自动探测",
          "description": "素材尺寸，可在 dry-run 时显式传入。"
        }
      ],
      "ai_usage": "根据主体位置把这条素材重构到目标画布：按画布比例和 focus_x/focus_y/zoom 计算剪映原生 crop，保留完整原素材和可调裁剪范围。先 --dry-run 检查 crop 与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "横屏素材转竖屏：--source-size 1920x1080 --width 1080 --height 1920。",
        "主体偏左：--focus-x 0.35 --zoom 1.2。"
      ],
      "notes": [
        "不内置人脸/人体检测，主体焦点需外部提供。",
        "原生 crop 非破坏性，不生成预裁代理。"
      ],
      "docs": "../skills/auto-reframe/SKILL.md",
      "gallery": [
        {
          "src": "assets/auto-reframe/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/auto-reframe/manifest.json"
    },
    {
      "id": "bgm-sfx",
      "name": "BGM 与音效",
      "category": "声音",
      "status": "ready",
      "summary": "独立音频轨：BGM、音效、淡入淡出与按口播区间自动压低背景音乐，使用剪映原生音频轨、音量与音量关键帧。",
      "tags": [
        "BGM",
        "音效",
        "独立音频轨",
        "淡入淡出",
        "自动压低",
        "关键帧"
      ],
      "native_first": true,
      "skill": "../skills/bgm-sfx/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/bgm-sfx/preview.mp4",
        "webm": "assets/bgm-sfx/preview.webm",
        "poster": "assets/bgm-sfx/preview.png",
        "live": "showcase/index.html?focus=bgm-sfx"
      },
      "variants": [
        {
          "id": "bgm",
          "name": "背景音乐",
          "status": "implemented",
          "description": "音量、淡入淡出、源入点、时长可配。"
        },
        {
          "id": "ducking",
          "name": "口播自动压低",
          "status": "implemented",
          "description": "--duck + --transcript 或 --duck-range 生成原生音量关键帧。"
        },
        {
          "id": "sfx",
          "name": "音效",
          "status": "implemented",
          "description": "每个音效一条独立音频轨，支持开始时间、音量、淡入淡出。"
        }
      ],
      "props": [
        {
          "name": "bgm",
          "type": "path",
          "default": "可选",
          "description": "背景音乐文件。"
        },
        {
          "name": "bgm_volume",
          "type": "number",
          "default": "0.25",
          "description": "BGM 音量。"
        },
        {
          "name": "bgm_fade_in / bgm_fade_out",
          "type": "seconds",
          "default": "1.0 / 1.5",
          "description": "BGM 淡入淡出。"
        },
        {
          "name": "duck_ranges / duck_level",
          "type": "ranges / number",
          "default": "转写或显式 / 0.35",
          "description": "口播区间压低 BGM 到 bgm_volume*duck_level。"
        },
        {
          "name": "sfx",
          "type": "Sfx[]",
          "default": "无",
          "description": "start / src / volume，可多个。"
        }
      ],
      "ai_usage": "给口播视频加 BGM 与音效：BGM 写入独立原生音频轨，按口播转写区间用音量关键帧自动压低，音效各自独立音频轨；主视频原声不变。先 --dry-run 检查轨道、ducking、keyframe 数量与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--bgm bgm.wav --duck --transcript 转写.json --sfx \"0.5|叮.wav|0.8\"。"
      ],
      "notes": [
        "已补齐本地后端 add_audio（原生 AudioSegment + fade + volume keyframes）。",
        "听感与音量比例需真实剪映人工确认。"
      ],
      "docs": "../skills/bgm-sfx/SKILL.md",
      "gallery": [
        {
          "src": "assets/bgm-sfx/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/bgm-sfx/manifest.json"
    },
    {
      "id": "broll-insert",
      "name": "补充画面插入",
      "category": "多画面",
      "status": "ready",
      "summary": "在指定时间插入补充画面（B-roll）：主口播轨保持完整时长、原声与节奏不变，补充画面在独立上层轨道出现，默认静音。",
      "tags": [
        "B-roll",
        "补充画面",
        "插入",
        "原声保留"
      ],
      "native_first": true,
      "skill": "../skills/broll-insert/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/broll-insert/preview.mp4",
        "webm": "assets/broll-insert/preview.webm",
        "poster": "assets/broll-insert/preview.png",
        "live": "showcase/index.html?focus=broll-insert"
      },
      "variants": [
        {
          "id": "broll-arg",
          "name": "命令行补充画面",
          "status": "implemented",
          "description": "--broll \"start-end|路径[|音量]\" 可重复。"
        },
        {
          "id": "broll-json",
          "name": "JSON 补充画面",
          "status": "implemented",
          "description": "--brolls 传入列表，支持 source_start 与 volume。"
        }
      ],
      "props": [
        {
          "name": "brolls",
          "type": "Broll[]",
          "default": "必填",
          "description": "src/start/end，可选 source_start、volume。"
        },
        {
          "name": "duration",
          "type": "seconds",
          "default": "自动探测",
          "description": "主视频时长。"
        }
      ],
      "ai_usage": "在指定时间给口播视频插入补充画面：主口播轨完整保留、原声不变，B-roll 在独立上层轨道出现，默认静音。先 --dry-run 检查轨道、main_track_preserved 与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--broll \"2-4|素材.mp4\"。",
        "多条 B-roll 用多个 --broll，时间窗不能重叠。"
      ],
      "notes": [
        "补充画面时间窗不能重叠。",
        "不自动添加转场。"
      ],
      "docs": "../skills/broll-insert/SKILL.md",
      "gallery": [
        {
          "src": "assets/broll-insert/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/broll-insert/manifest.json"
    },
    {
      "id": "chapter-title",
      "name": "章节标题与栏目条",
      "category": "文字包装",
      "status": "ready",
      "summary": "生成章节标题、小节标签和顶部栏目条：一条常驻栏目条底板加按章节切换的原生章节标题/副标题文字轨；章节时间不能重叠或越界。",
      "tags": [
        "章节",
        "小节",
        "栏目条",
        "标题",
        "原生文字轨"
      ],
      "native_first": true,
      "skill": "../skills/chapter-title/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/chapter-title/preview.mp4",
        "webm": "assets/chapter-title/preview.webm",
        "poster": "assets/chapter-title/preview.png",
        "live": "showcase/index.html?focus=chapter-title"
      },
      "variants": [
        {
          "id": "chapter-json",
          "name": "章节 JSON",
          "status": "implemented",
          "description": "--chapters 传入 [{start,end,title,subtitle}]。"
        },
        {
          "id": "chapter-arg",
          "name": "命令行章节",
          "status": "implemented",
          "description": "--chapter \"00:00-00:04|标题|副标题\" 可重复。"
        },
        {
          "id": "no-bar",
          "name": "无栏目条",
          "status": "implemented",
          "description": "--no-bar 只保留章节文字轨。"
        }
      ],
      "props": [
        {
          "name": "chapters",
          "type": "Chapter[]",
          "default": "必填",
          "description": "章节起止时间与标题，不能重叠或越界。"
        },
        {
          "name": "bar",
          "type": "boolean",
          "default": "true",
          "description": "顶部栏目条底板，位置 y=0.62。"
        },
        {
          "name": "bar_alpha",
          "type": "number",
          "default": "0.62",
          "description": "栏目条透明度。"
        }
      ],
      "ai_usage": "给这条视频加章节标题和栏目条：传入不重叠的章节时间表，生成常驻顶部栏目条与按章节切换的原生章节标题/副标题轨。先 --dry-run 检查章节片段数量、时间和校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--chapter \"00:00-00:04|开场|先抛问题\" --chapter \"00:04-00:12|方法\"。",
        "章节重叠时脚本会直接报错。"
      ],
      "notes": [
        "栏目条为纯色图片图层，文字为独立原生文字轨。",
        "不生成章节进度条，进度展示用 progress-indicator。"
      ],
      "docs": "../skills/chapter-title/SKILL.md",
      "gallery": [
        {
          "src": "assets/chapter-title/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/chapter-title/manifest.json"
    },
    {
      "id": "color-preset",
      "name": "原生调色预设",
      "category": "画面强调",
      "status": "partial",
      "summary": "常用原生调色预设：自然、通透、暖色、对比增强、电影感、黑白，写入剪映原生滤镜（FilterType + 强度），不烧录、不生成新素材。",
      "tags": [
        "调色",
        "滤镜",
        "预设",
        "原生滤镜"
      ],
      "native_first": true,
      "skill": "../skills/color-preset/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/color-preset/preview.mp4",
        "webm": "assets/color-preset/preview.webm",
        "poster": "assets/color-preset/preview.png",
        "live": "showcase/index.html?focus=color-preset"
      },
      "variants": [
        {
          "id": "presets",
          "name": "预设列表",
          "status": "implemented",
          "description": "natural→自然，clear→清透自然，warm→云暖，contrast→鲜明，cinematic→质感电影，mono→高清黑白。"
        },
        {
          "id": "intensity",
          "name": "自定义强度",
          "status": "implemented",
          "description": "--intensity 0-100 覆盖预设强度。"
        }
      ],
      "props": [
        {
          "name": "preset",
          "type": "enum",
          "default": "natural",
          "description": "调色预设名。"
        },
        {
          "name": "intensity",
          "type": "number",
          "default": "预设值",
          "description": "滤镜强度 0-100。"
        }
      ],
      "ai_usage": "给这条视频套一个常用原生调色预设：写入剪映原生滤镜类型与强度，不烧录不生成新素材。先 --dry-run 检查 preset/filter_type/intensity 与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--preset warm --intensity 55。",
        "--preset contrast。"
      ],
      "notes": [
        "实验性：滤镜结构已测试，实际观感需真实剪映确认。",
        "只做整段统一滤镜，不做局部调色或 LUT。"
      ],
      "docs": "../skills/color-preset/SKILL.md",
      "gallery": [
        {
          "src": "assets/color-preset/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/color-preset/manifest.json"
    },
    {
      "id": "comparison-card",
      "name": "对比卡片",
      "category": "文字包装",
      "status": "ready",
      "summary": "A/B、前后对比、两个观点或两组数据的对比卡片：左右两块原生纯色底板 + 各自标题与要点原生文字轨 + 中间 VS 标识。",
      "tags": [
        "对比",
        "A/B",
        "前后对比",
        "观点",
        "数据"
      ],
      "native_first": true,
      "skill": "../skills/comparison-card/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/comparison-card/preview.mp4",
        "webm": "assets/comparison-card/preview.webm",
        "poster": "assets/comparison-card/preview.png",
        "live": "showcase/index.html?focus=comparison-card"
      },
      "variants": [
        {
          "id": "text-compare",
          "name": "双栏对比",
          "status": "implemented",
          "description": "左右各 1-4 条要点，标题分色（蓝/红）。"
        },
        {
          "id": "window",
          "name": "时间窗",
          "status": "implemented",
          "description": "--start/--end 控制展示时段。"
        }
      ],
      "props": [
        {
          "name": "left_title / right_title",
          "type": "string",
          "default": "必填",
          "description": "左右标题。"
        },
        {
          "name": "left_items / right_items",
          "type": "string[]",
          "default": "各 1-4 条",
          "description": "左右要点。"
        },
        {
          "name": "start / end",
          "type": "seconds",
          "default": "0 / 视频结尾",
          "description": "展示时间窗。"
        }
      ],
      "ai_usage": "在指定时间窗给这条视频加 A/B 对比卡片：左右两块底板、各自标题与要点原生文字轨和中间 VS 标识。先 --dry-run 检查轨道与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--left-title 之前 --left-point 没有字幕 --right-title 之后 --right-point 双轨字幕。"
      ],
      "notes": [
        "每列要点为单个多行文字块；底板为纯色图片图层。"
      ],
      "docs": "../skills/comparison-card/SKILL.md",
      "gallery": [
        {
          "src": "assets/comparison-card/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/comparison-card/manifest.json"
    },
    {
      "id": "core-workflow",
      "name": "时间线与剪映适配基础",
      "category": "基础设施",
      "status": "ready",
      "summary": "用统一 Timeline 组合视频、正文、强调词和标题，经过校验器后生成 JSON、ASS 预览和剪映操作计划，避免直接手写大段草稿 JSON。",
      "tags": [
        "Timeline",
        "校验",
        "剪映操作计划",
        "预览"
      ],
      "native_first": true,
      "preview": {
        "type": "flow",
        "steps": [
          "组件组合",
          "Timeline",
          "Validator",
          "预览 / 剪映操作计划"
        ]
      },
      "props": [
        {
          "name": "Timeline",
          "type": "core model",
          "default": "-",
          "description": "工具无关的视频时间线。"
        },
        {
          "name": "TimelineValidator",
          "type": "validator",
          "default": "-",
          "description": "检查重叠、越界、安全区、强调色和位置。"
        },
        {
          "name": "JianyingPlan",
          "type": "adapter plan",
          "default": "-",
          "description": "把 Timeline 转换为剪映后端可执行的操作序列。"
        }
      ],
      "ai_usage": "先用 AI剪辑组件生成 Timeline，再运行 TimelineValidator；校验通过后生成预览和剪映操作计划，不直接手写大段剪映草稿。",
      "examples": [
        "预览与草稿必须使用同一个 Timeline。",
        "真正的剪映本地后端尚未完成，当前提供操作计划和后端协议。"
      ],
      "notes": [
        "核心时间线与剪映版本解耦。",
        "默认不调用付费剪辑 Agent。"
      ],
      "docs": "../README.md",
      "manifest": "components/core-workflow/manifest.json"
    },
    {
      "id": "dialogue-captions",
      "name": "双人对话字幕",
      "category": "主题与字幕",
      "status": "ready",
      "summary": "双人对话按说话人分别显示字幕：转写片段带 speaker 字段，生成两条独立剪映原生文字轨，左右或上下分区摆放，第一位白色、第二位暖黄色。",
      "tags": [
        "对话字幕",
        "双人",
        "说话人",
        "分轨字幕",
        "原生文字轨"
      ],
      "native_first": true,
      "skill": "../skills/dialogue-captions/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/dialogue-captions/preview.mp4",
        "webm": "assets/dialogue-captions/preview.webm",
        "poster": "assets/dialogue-captions/preview.png",
        "live": "showcase/index.html?focus=dialogue-captions"
      },
      "variants": [
        {
          "id": "left-right",
          "name": "左右分区",
          "status": "implemented",
          "description": "A 左下 x=-0.48，B 右下 x=0.48，行宽 <= 0.42。"
        },
        {
          "id": "top-bottom",
          "name": "上下分区",
          "status": "implemented",
          "description": "A 上半区底部 y=0.16，B 下半区底部 y=-0.82。"
        }
      ],
      "props": [
        {
          "name": "transcript",
          "type": "path",
          "default": "必填",
          "description": "segments 含 speaker/start/end/text。"
        },
        {
          "name": "layout",
          "type": "enum",
          "default": "left-right",
          "description": "left-right 或 top-bottom。"
        }
      ],
      "ai_usage": "给双人对话视频做按说话人分区的字幕：读取带 speaker 的转写，生成说话人 A/B 两条独立原生文字轨，按左右或上下分区显示，最多两位说话人。先 --dry-run 检查轨道与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--transcript 对话.json --layout left-right。"
      ],
      "notes": [
        "最多两位说话人；缺少 speaker 时默认归入 A。",
        "颜色：第一位白色，第二位暖黄色。"
      ],
      "docs": "../skills/dialogue-captions/SKILL.md",
      "gallery": [
        {
          "src": "assets/dialogue-captions/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/dialogue-captions/manifest.json"
    },
    {
      "id": "follow-end-card",
      "name": "关注引导片尾",
      "category": "模板",
      "status": "ready",
      "summary": "黑底、圆形头像、红色加号切换为对勾，下面两行黄色关注文案，默认用于所有模板展示视频的统一收尾。",
      "tags": [
        "9:16",
        "1.3秒",
        "片尾",
        "关注引导"
      ],
      "native_first": true,
      "skill": "../skills/follow-end-card/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/follow-end-card/preview.mp4",
        "poster": "assets/follow-end-card/contact_sheet.png"
      },
      "gallery": [
        {
          "src": "assets/follow-end-card/contact_sheet.png",
          "caption": "加号状态与对勾状态"
        }
      ],
      "props": [
        {
          "name": "avatar_image",
          "type": "image path",
          "default": "必填",
          "description": "头像原图。"
        },
        {
          "name": "line1",
          "type": "string",
          "default": "关注我",
          "description": "第一行文案。"
        },
        {
          "name": "line2",
          "type": "string",
          "default": "学剪辑超简单",
          "description": "第二行文案。"
        },
        {
          "name": "duration",
          "type": "number",
          "default": "1.3s",
          "description": "整体时长。"
        },
        {
          "name": "accent",
          "type": "color",
          "default": "#FC254B",
          "description": "加号和对勾颜色。"
        },
        {
          "name": "text_color",
          "type": "color",
          "default": "#F6D403",
          "description": "两行 CTA 文字颜色。"
        },
        {
          "name": "audio_path",
          "type": "audio path",
          "default": "可选",
          "description": "短音效或音乐尾音。"
        }
      ],
      "ai_usage": "用 FollowEndCard 给模板展示视频加统一片尾：关注我 / 学剪辑超简单，1.3 秒，黑底、圆形头像、红色加号变对勾。",
      "examples": [
        "头像可以换，文案保持“关注我 / 学剪辑超简单”。",
        "先生成预览视频，再放入模板展示片末尾。"
      ],
      "notes": [
        "已作为 AI剪辑模板展示的标准片尾。",
        "操作 Skill：skills/follow-end-card/scripts/run.py，支持头像/文案/颜色/时长参数化与 --dry-run。",
        "模板渲染输出为 Pillow + ffmpeg 渲染的 mp4，不是剪映原生可编辑草稿。",
        "仓库演示头像和音效仅作示例，公开分发前应确认素材权利。"
      ],
      "docs": "../templates/follow-end-card/README.md",
      "manifest": "components/follow-end-card/manifest.json"
    },
    {
      "id": "fuying-captions",
      "name": "扶鹰字幕主题",
      "category": "主题与字幕",
      "status": "ready",
      "summary": "扶鹰字幕主题：Arial 优先、缺失回退微软雅黑的双轨关键词字幕，正文白字黑边在底部，强调词在独立轨道重复展示并使用亮蓝、朱红、暖黄三色。",
      "tags": [
        "扶鹰",
        "Arial",
        "微软雅黑",
        "双轨字幕",
        "三色",
        "关键词"
      ],
      "native_first": true,
      "skill": "../skills/fuying-captions/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/fuying-captions/preview.mp4",
        "webm": "assets/fuying-captions/preview.webm",
        "poster": "assets/fuying-captions/preview.png",
        "live": "showcase/index.html?focus=fuying-captions"
      },
      "variants": [
        {
          "id": "transcript",
          "name": "口播转写输入",
          "status": "implemented",
          "description": "segments/start/end/text，可带 keyword/keywords 与 color。"
        },
        {
          "id": "timed-script",
          "name": "带时间戳口播稿",
          "status": "implemented",
          "description": "[mm:ss-mm:ss] 正文 | 关键词=blue，缺少时间戳时报错要求先转写。"
        },
        {
          "id": "font-fallback",
          "name": "字体回退链",
          "status": "implemented",
          "description": "Arial → 微软雅黑 → 经典雅黑；回退结果写入样式、操作计划和后端操作记录。"
        }
      ],
      "props": [
        {
          "name": "theme",
          "type": "Theme",
          "default": "FUYING",
          "description": "Arial + 回退链；正文 size 12 白字黑边 y=-0.82；强调词 size 14 y=-0.58；无动画。"
        },
        {
          "name": "palette",
          "type": "enum set",
          "default": "blue/red/yellow",
          "description": "亮蓝 #4DA3FF、朱红 #FF5A4A、暖黄 #FFD400，最多三种。"
        },
        {
          "name": "max_chars",
          "type": "number",
          "default": "18",
          "description": "自动分句单条最大字数，0 关闭。"
        }
      ],
      "ai_usage": "用扶鹰字幕主题给这条口播视频做双轨关键词字幕：Arial 优先，缺失时回退微软雅黑并显式记录；正文白字黑边在底部独立正文轨，关键词在独立强调轨重复展示，最多亮蓝、朱红、暖黄三色、无动画。先 --dry-run 校验，确认后写入专用测试草稿；没有口播转写时先要求转写。",
      "examples": [
        "给口播转写做扶鹰字幕：--transcript，先 --dry-run。",
        "需要确认字体是否回退：检查报告 font/font_fallbacks 与后端 font_resolved。"
      ],
      "notes": [
        "剪映内置字体枚举没有 Arial 和微软雅黑，实际落到回退链最后的经典雅黑并记录 font_fallback_used=true。",
        "与 keyword-captions 共用解析、分句与语义分类逻辑。"
      ],
      "docs": "../skills/fuying-captions/SKILL.md",
      "gallery": [
        {
          "src": "assets/fuying-captions/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/fuying-captions/manifest.json"
    },
    {
      "id": "key-point-popup",
      "name": "重点弹窗",
      "category": "文字包装",
      "status": "partial",
      "summary": "在关键词、数字或结论出现时弹出重点提示：圆角底板使用剪映原生矩形蒙版，文字为原生文字轨，可选原生缩放关键帧做弹出效果。",
      "tags": [
        "重点",
        "关键词",
        "数字",
        "结论",
        "蒙版",
        "关键帧"
      ],
      "native_first": true,
      "skill": "../skills/key-point-popup/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/key-point-popup/preview.mp4",
        "webm": "assets/key-point-popup/preview.webm",
        "poster": "assets/key-point-popup/preview.png",
        "live": "showcase/index.html?focus=key-point-popup"
      },
      "variants": [
        {
          "id": "pop",
          "name": "缩放弹出",
          "status": "implemented",
          "description": "底板写入 uniform_scale 关键帧 0.85→1.0（0.18 秒）。"
        },
        {
          "id": "static",
          "name": "静态弹窗",
          "status": "implemented",
          "description": "--no-pop 关闭关键帧。"
        },
        {
          "id": "label",
          "name": "上方标签",
          "status": "implemented",
          "description": "--label 生成独立标签文字轨。"
        }
      ],
      "props": [
        {
          "name": "keyword / label",
          "type": "string",
          "default": "keyword 必填",
          "description": "关键词/数字/结论与可选标签。"
        },
        {
          "name": "start / end",
          "type": "seconds",
          "default": "必填",
          "description": "弹窗时间窗。"
        },
        {
          "name": "color",
          "type": "enum",
          "default": "yellow",
          "description": "blue / red / yellow。"
        },
        {
          "name": "pop",
          "type": "boolean",
          "default": "true",
          "description": "是否写缩放关键帧。"
        }
      ],
      "ai_usage": "在关键词、数字或结论处给这条视频加重点弹窗：圆角底板用原生矩形蒙版，文字用原生文字轨，默认加缩放关键帧弹出。先 --dry-run 检查 mask 与关键帧和校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--keyword \"三年\" --label \"数字\" --start 1 --end 3。"
      ],
      "notes": [
        "实验性：原生蒙版与关键帧已通过草稿结构测试，需在真实剪映中确认视觉效果。",
        "文字本身暂无弹出关键帧。",
        "状态：实验性（partial）。"
      ],
      "docs": "../skills/key-point-popup/SKILL.md",
      "gallery": [
        {
          "src": "assets/key-point-popup/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/key-point-popup/manifest.json"
    },
    {
      "id": "keyword-captions",
      "name": "关键词字幕（烟波宋三色双轨）",
      "category": "主题与字幕",
      "status": "ready",
      "summary": "把带时间的口播转写或口播稿整理成两条独立剪映原生文字轨：自动分句并按字符占比对齐时间，正文白字黑边，关键词按语义分类着色后在上方强调轨重复展示，最多亮蓝、朱红、暖黄三种强调色，无动画。",
      "tags": [
        "关键词",
        "双轨字幕",
        "烟波宋",
        "三色",
        "口播转写",
        "自动分句",
        "语义分类",
        "原生文字轨"
      ],
      "native_first": true,
      "skill": "../skills/keyword-captions/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/keyword-captions/preview.mp4",
        "webm": "assets/keyword-captions/preview.webm",
        "poster": "assets/keyword-captions/preview.png",
        "live": "preview.html?spec=keyword-captions"
      },
      "gallery": [
        {
          "src": "assets/keyword-captions/preview.gif",
          "caption": "示意动画：正文轨与关键词强调轨分开，三色语义切换"
        }
      ],
      "variants": [
        {
          "id": "transcript-json",
          "name": "口播转写 JSON",
          "status": "implemented",
          "description": "读取 segments/start/end/text，可在片段上附带 keyword/keywords 与 color；生成正文轨与强调轨。"
        },
        {
          "id": "timed-script",
          "name": "带时间戳口播稿",
          "status": "implemented",
          "description": "每行 [mm:ss-mm:ss] 正文 | 关键词=blue；缺少时间戳时直接报错，提示先转写。"
        },
        {
          "id": "keywords-file",
          "name": "关键词表",
          "status": "implemented",
          "description": "用 --keywords 传入关键词与颜色，按最长命中匹配正文；未命中时回退到片段关键词或自动提取。"
        },
        {
          "id": "auto-split",
          "name": "自动分句与时间对齐",
          "status": "implemented",
          "description": "超过 --max-chars（默认 18 字）的转写片段按句末标点、逗号顿号与字数上限拆分，按字符占比在原片段内顺序分配时间，不重叠；传 0 关闭。"
        },
        {
          "id": "semantic-classification",
          "name": "关键词识别与语义分类",
          "status": "implemented",
          "description": "自动提取按分句打分（数字/结果/冲突/情绪/实体优先，过长降权）；语义分类 number/result→蓝、conflict/emotion→红、entity/topic→黄，记录 semantic_category。"
        },
        {
          "id": "auto-keywords",
          "name": "自动提取关键词",
          "status": "implemented",
          "description": "未显式提供关键词时按分句打分提取强调词，并按语义分类推断颜色；结果标记 keyword_source=auto。"
        }
      ],
      "props": [
        {
          "name": "source",
          "type": "video path",
          "default": "必填",
          "description": "视频素材绝对路径，写入时间线的视频轨。"
        },
        {
          "name": "transcript / script",
          "type": "path",
          "default": "二选一必填",
          "description": "口播转写 JSON 或带时间戳口播稿；两者都缺失时提示先提供转写。"
        },
        {
          "name": "keywords",
          "type": "path",
          "default": "无",
          "description": "可选关键词表：JSON 数组/对象或每行 关键词=颜色。"
        },
        {
          "name": "auto_keywords",
          "type": "boolean",
          "default": "true",
          "description": "是否允许自动从正文提取关键词；关闭后缺少显式关键词会报错。"
        },
        {
          "name": "max_chars",
          "type": "number",
          "default": "18",
          "description": "自动分句时单条字幕的最大字数；按字符占比对齐时间；传 0 关闭自动分句。"
        },
        {
          "name": "semantic_category",
          "type": "enum",
          "default": "自动分类",
          "description": "number/result→蓝，conflict/emotion→红，entity/topic→黄；显式 color 优先，分类结果仍记录。"
        },
        {
          "name": "theme",
          "type": "Theme",
          "default": "YANBO_THREE_COLOR",
          "description": "烟波宋；正文 size 12 白字黑边 y=-0.82，强调词 size 14 y=-0.58，无动画。"
        },
        {
          "name": "palette",
          "type": "enum set",
          "default": "blue/red/yellow",
          "description": "亮蓝 #4DA3FF、朱红 #FF5A4A、暖黄 #FFD400，整条成片最多三种。"
        },
        {
          "name": "canvas",
          "type": "Canvas",
          "default": "1080x1440 / 30fps",
          "description": "默认 3:4 竖屏画布，可通过 CLI 的 --width / --height / --fps 覆盖。"
        }
      ],
      "ai_usage": "用烟波宋三色主题给这条口播视频做关键词字幕：读取带时间戳的口播转写 JSON 或带时间戳口播稿，超长片段按 --max-chars 自动分句并按字符占比对齐时间，生成两条独立剪映原生文字轨——正文轨保留整句、白字黑边；强调轨每句只放一个关键词（必须是正文子串），按语义分类着色：number/result 蓝、conflict/emotion 红、entity/topic 黄，整片最多三色、不加动画。先跑 --dry-run 校验计划和报告，确认后再写入专用测试草稿；没有口播转写时先要求转写，不要凭空编造字幕。",
      "examples": [
        "用户给一条视频和口播转写 JSON：直接生成正文轨 + 强调轨，先 --dry-run 输出计划和校验报告。",
        "转写片段太长：默认按 18 字自动分句，时间按字符占比分配；需要更短字幕时调小 --max-chars。",
        "用户给带时间戳的口播稿：每行 [mm:ss-mm:ss] 正文 | 关键词=blue，关键词和颜色可省略。",
        "用户只想控制部分关键词：用 --keywords 传入关键词表，未命中的句子回退到自动提取。",
        "关键词按语义分类自动着色：三年→蓝（number）、失败→红（conflict）、辅导老师→黄（entity）。",
        "只有纯文本口播稿、没有时间戳：提示先转写为带时间戳 JSON，不凭空生成时间轴。",
        "关键词必须来自正文，只重复展示，不改写或新增文案。",
        "测试时复用同一个组件测试草稿，不每次新建。"
      ],
      "notes": [
        "每句正文只支持一个强调关键词；多关键词需求先拆句。",
        "自动分句按字符占比估算时间，不做逐字强制对齐；单句超长硬切可能切断词语。",
        "自动提取与语义分类是确定性规则和词典，结果标记 keyword_source=auto 与 semantic_category，重要成片建议人工核对。",
        "动态预览由 catalog/preview.html 代码生成，再编码为 MP4/WebM/GIF；仅作组件示意，不是剪映导出成片。",
        "剪映原生文字轨写入，不烧录进视频，不调用付费剪映 MCP 或云端能力。",
        "公开预览不得提交未打码的人物素材，详见 docs/PUBLIC_MEDIA_PRIVACY.md。"
      ],
      "docs": "../skills/ai-jianji/references/components.md",
      "manifest": "components/keyword-captions/manifest.json"
    },
    {
      "id": "mask-shape",
      "name": "原生形状蒙版",
      "category": "画面强调",
      "status": "partial",
      "summary": "矩形、圆形、线性、镜面、爱心、星形等剪映原生蒙版与局部显示，写入原生 mask 字段（中心、大小、旋转、羽化、反转、矩形宽度与圆角）。",
      "tags": [
        "蒙版",
        "矩形",
        "圆形",
        "线性",
        "局部显示"
      ],
      "native_first": true,
      "skill": "../skills/mask-shape/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/mask-shape/preview.mp4",
        "webm": "assets/mask-shape/preview.webm",
        "poster": "assets/mask-shape/preview.png",
        "live": "showcase/index.html?focus=mask-shape"
      },
      "variants": [
        {
          "id": "shapes",
          "name": "六种蒙版形状",
          "status": "implemented",
          "description": "矩形 / 圆形 / 线性 / 镜面 / 爱心 / 星形。"
        },
        {
          "id": "rect-options",
          "name": "矩形宽度与圆角",
          "status": "implemented",
          "description": "仅矩形蒙版支持 rect_width 与 round_corner。"
        }
      ],
      "props": [
        {
          "name": "mask_type",
          "type": "enum",
          "default": "矩形",
          "description": "剪映中文蒙版类型。"
        },
        {
          "name": "size / rotation / feather / invert",
          "type": "number / number / number / boolean",
          "default": "0.6 / 0 / 0 / false",
          "description": "蒙版主尺寸、旋转、羽化、反转。"
        },
        {
          "name": "rect_width / round_corner",
          "type": "number",
          "default": "无",
          "description": "仅矩形蒙版可用。"
        }
      ],
      "ai_usage": "给这条视频加原生形状蒙版做局部显示：选择蒙版类型并设置中心、大小、旋转、羽化或圆角，写入剪映原生 mask。先 --dry-run 检查 mask 与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--mask-type 圆形 --size 0.6 --feather 10。",
        "--mask-type 矩形 --size 0.5 --rect-width 0.8 --round-corner 20。"
      ],
      "notes": [
        "实验性：蒙版写入 materials.masks 并通过结构测试，需真实剪映确认视觉效果。",
        "每个片段只支持一个蒙版。"
      ],
      "docs": "../skills/mask-shape/SKILL.md",
      "gallery": [
        {
          "src": "assets/mask-shape/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/mask-shape/manifest.json"
    },
    {
      "id": "opening-hook",
      "name": "开头钩子包装",
      "category": "文字包装",
      "status": "ready",
      "summary": "在开头叠加标题、钩子、副标题和标签，并用半透明遮罩提高可读性；只增加原生文字与遮罩图层，不剪原视频、不改原声和原有节奏。",
      "tags": [
        "开头",
        "钩子",
        "标题",
        "前三秒",
        "遮罩"
      ],
      "native_first": true,
      "skill": "../skills/opening-hook/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/opening-hook/preview.mp4",
        "webm": "assets/opening-hook/preview.webm",
        "poster": "assets/opening-hook/preview.png",
        "live": "showcase/index.html?focus=opening-hook"
      },
      "variants": [
        {
          "id": "hook-title",
          "name": "主标题钩子",
          "status": "implemented",
          "description": "大号粗体原生文字，默认覆盖前 3 秒。"
        },
        {
          "id": "subhook-tag",
          "name": "副标题与标签",
          "status": "implemented",
          "description": "可选副标题与暖黄色小标签。"
        },
        {
          "id": "scrim",
          "name": "半透明遮罩",
          "status": "implemented",
          "description": "纯色图层透明度 0-1 可调，--scrim-alpha 0 关闭。"
        }
      ],
      "props": [
        {
          "name": "hook / subhook / tag",
          "type": "string",
          "default": "hook 必填",
          "description": "开头主标题、副标题与顶部标签。"
        },
        {
          "name": "hook_duration / start",
          "type": "seconds",
          "default": "3.0 / 0.0",
          "description": "钩子覆盖时间窗。"
        },
        {
          "name": "scrim_alpha",
          "type": "number",
          "default": "0.42",
          "description": "半透明黑遮罩透明度，0 关闭。"
        }
      ],
      "ai_usage": "给这条视频做开头钩子包装：叠加原生钩子标题、副标题、标签和半透明遮罩，覆盖前 3 秒；原视频轨保持完整时长、原声和原有节奏不变。先 --dry-run 检查轨道与 source_preserved=true，确认后写入专用测试草稿。",
      "examples": [
        "用户要“前三秒重点包装”：--hook --subhook --tag，默认 3 秒。",
        "不想压暗画面：--scrim-alpha 0。"
      ],
      "notes": [
        "不包含逐字动画；只做静态文字叠加。",
        "基础视频轨不被裁剪、不变速、不静音。"
      ],
      "docs": "../skills/opening-hook/SKILL.md",
      "gallery": [
        {
          "src": "assets/opening-hook/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/opening-hook/manifest.json"
    },
    {
      "id": "pause-tightening",
      "name": "口播停顿收紧",
      "category": "节奏",
      "status": "ready",
      "summary": "检测口播里的停顿、换气、整句口癖和重复开头，默认每处保留约 0.2 秒自然停顿，输出切点清单和 source range plan，用剪映原生多段视频轨与源素材入点收紧节奏；不预渲染代理、不吞字。",
      "tags": [
        "停顿",
        "换气",
        "口癖",
        "重复开头",
        "节奏",
        "source range",
        "原生多段"
      ],
      "native_first": true,
      "skill": "../skills/pause-tightening/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/pause-tightening/preview.mp4",
        "webm": "assets/pause-tightening/preview.webm",
        "poster": "assets/pause-tightening/preview.png",
        "live": "showcase/index.html?focus=pause-tightening"
      },
      "variants": [
        {
          "id": "transcript-pauses",
          "name": "转写停顿收紧",
          "status": "implemented",
          "description": "按转写片段间空隙切掉多余停顿，每处保留约 keep-pause 秒；空隙不超过 breath-max 记 breath，超过记 pause。"
        },
        {
          "id": "audio-silences",
          "name": "无转写静音检测",
          "status": "implemented",
          "description": "用本地 ffmpeg silencedetect 检测静音区间，按同一规则生成切点；ffmpeg 只做分析，不生成代理。"
        },
        {
          "id": "filler-cleanup",
          "name": "整句口癖清理",
          "status": "implemented",
          "description": "只删除整句仅由口癖词和标点组成的片段，含实际内容的句子不切、不改字。"
        },
        {
          "id": "repeat-start-cleanup",
          "name": "重复开头清理",
          "status": "implemented",
          "description": "后一句以完整前一句为前缀（含完全相同）时删除前一句，保留完整说出的后一句。"
        },
        {
          "id": "captions-remap",
          "name": "字幕重映射",
          "status": "implemented",
          "description": "转写模式下把保留句子映射到收紧后的时间线，写入一条原生口播字幕轨；--no-captions 可关闭。"
        },
        {
          "id": "reviewed-plan-reuse",
          "name": "复用已确认计划写入",
          "status": "implemented",
          "description": "dry-run 报告可直接作为 --plan 输入写入草稿，保证写入内容与用户确认的切点一致。"
        }
      ],
      "props": [
        {
          "name": "source",
          "type": "video path",
          "default": "必填",
          "description": "视频素材绝对路径；多段切分复用同一条原视频。"
        },
        {
          "name": "transcript",
          "type": "path",
          "default": "可选",
          "description": "口播转写 JSON（segments/start/end/text）；省略时用本地 ffmpeg 静音检测。"
        },
        {
          "name": "keep_pause",
          "type": "number",
          "default": "0.2",
          "description": "每处停顿保留的自然停顿秒数，不吞字。"
        },
        {
          "name": "breath_max",
          "type": "number",
          "default": "1.0",
          "description": "不超过该秒数的停顿标记为 breath，超过标记为 pause。"
        },
        {
          "name": "noise / silence_min",
          "type": "string / number",
          "default": "-35dB / 0.3",
          "description": "无转写静音检测的噪声阈值与最短静音时长。"
        },
        {
          "name": "captions",
          "type": "boolean",
          "default": "true",
          "description": "转写模式是否生成重映射后的原生口播字幕轨；--no-captions 关闭。"
        },
        {
          "name": "plan",
          "type": "path",
          "default": "无",
          "description": "复用 dry-run 报告或切点计划 JSON 写入，不重新检测；源视频必须一致。"
        },
        {
          "name": "canvas",
          "type": "Canvas",
          "default": "1080x1920 / 30fps",
          "description": "默认竖屏画布，可通过 --width / --height / --fps 覆盖。"
        }
      ],
      "ai_usage": "用 pause-tightening 收紧这条口播视频的节奏：有口播转写 JSON 时检测停顿、换气、整句口癖和重复开头；没有转写时用本地 ffmpeg 静音检测。默认每处停顿保留约 0.2 秒自然停顿，只删除整句口癖和重复开头的前一句，不切句中文字、不改写字幕。先跑 --dry-run 输出切点清单、source range plan 和校验报告，向用户汇报确认后再用同一份 --plan 报告写入专用测试草稿。所有剪切写成剪映原生多段视频轨与源素材入点，不预渲染代理，不调用付费剪映 MCP。",
      "examples": [
        "用户给视频和口播转写：先 --dry-run 输出切点清单与 source range plan，确认后写入。",
        "用户只给视频没有转写：用本地静音检测只收紧停顿和换气，并说明无法检测口癖和重复开头。",
        "转写里有“嗯，那个。”整句口癖或重复开头的前一句：整句删除，保留完整句子和字幕。",
        "用户觉得保留的停顿太短或太长：调整 --keep-pause（默认 0.2 秒）后重新 dry-run。",
        "写入必须基于用户确认过的报告：--plan build/pause_plan.json，不重新检测。",
        "测试时复用同一个组件测试草稿，不每次新建。"
      ],
      "notes": [
        "多段视频轨每段写入剪映原生 source_timerange 与 target_timerange，引用同一条原始素材，不生成预裁代理。",
        "口癖只按整句识别，不切句内夹杂的口癖词；重复开头只按完整前缀规则判断。",
        "无转写时仅能检测静音，口癖和重复开头检测需要口播转写。",
        "本地后端已支持源素材入点 source_start 与多段切分；独立音频轨仍未接入。",
        "公开预览不得提交未打码的人物素材，详见 docs/PUBLIC_MEDIA_PRIVACY.md。"
      ],
      "docs": "../docs/NATIVE_FIRST.md",
      "gallery": [
        {
          "src": "assets/pause-tightening/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/pause-tightening/manifest.json"
    },
    {
      "id": "picture-in-picture",
      "name": "画中画",
      "category": "多画面",
      "status": "partial",
      "summary": "主视频保持原样，叠加视频或图片小窗，支持剪映原生位置、缩放、圆角/圆形/矩形蒙版与独立音量控制。",
      "tags": [
        "画中画",
        "小窗",
        "蒙版",
        "圆角",
        "音量"
      ],
      "native_first": true,
      "skill": "../skills/picture-in-picture/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/picture-in-picture/preview.mp4",
        "webm": "assets/picture-in-picture/preview.webm",
        "poster": "assets/picture-in-picture/preview.png",
        "live": "showcase/index.html?focus=picture-in-picture"
      },
      "variants": [
        {
          "id": "rounded",
          "name": "圆角小窗",
          "status": "implemented",
          "description": "矩形蒙版 + round_corner。"
        },
        {
          "id": "circle",
          "name": "圆形小窗",
          "status": "implemented",
          "description": "圆形蒙版。"
        },
        {
          "id": "audio",
          "name": "音频控制",
          "status": "implemented",
          "description": "volume=0 静音，>0 保留小窗原声。"
        }
      ],
      "props": [
        {
          "name": "overlay",
          "type": "path",
          "default": "必填",
          "description": "小窗视频或图片。"
        },
        {
          "name": "start / end",
          "type": "seconds",
          "default": "0 / 结尾",
          "description": "小窗时间窗。"
        },
        {
          "name": "x / y",
          "type": "number",
          "default": "0.72 / -0.72",
          "description": "小窗位置 -1..1。"
        },
        {
          "name": "overlay_width",
          "type": "number",
          "default": "0.36",
          "description": "小窗宽度比例 0-1。"
        },
        {
          "name": "mask",
          "type": "enum",
          "default": "rounded",
          "description": "rounded / circle / rect / none。"
        },
        {
          "name": "volume",
          "type": "number",
          "default": "0.0",
          "description": "小窗音量，0 为静音。"
        }
      ],
      "ai_usage": "给主视频加一个画中画小窗：主视频不变，小窗写入原生位置、缩放、圆角或圆形蒙版，音量可静音或保留。先 --dry-run 检查轨道、muted 与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--overlay 小窗.mp4 --start 1 --end 4 --mask rounded --volume 0。"
      ],
      "notes": [
        "实验性：原生蒙版与变换结构已测试，需真实剪映确认视觉。",
        "不自动抠像，不做小窗移动关键帧。"
      ],
      "docs": "../skills/picture-in-picture/SKILL.md",
      "gallery": [
        {
          "src": "assets/picture-in-picture/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/picture-in-picture/manifest.json"
    },
    {
      "id": "privacy-mask",
      "name": "隐私打码",
      "category": "安全合规",
      "status": "partial",
      "summary": "公开预览的人脸打码或遮挡：mosaic 模式用本地 FFmpeg 像素化生成不可逆打码预览文件（回退能力并记录原因）；box 模式在草稿里生成可编辑纯色遮挡块（可逆，仅供内部预览）。",
      "tags": [
        "隐私",
        "人脸打码",
        "马赛克",
        "遮挡",
        "回退能力"
      ],
      "native_first": false,
      "skill": "../skills/privacy-mask/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/privacy-mask/preview.mp4",
        "webm": "assets/privacy-mask/preview.webm",
        "poster": "assets/privacy-mask/preview.png",
        "live": "showcase/index.html?focus=privacy-mask"
      },
      "variants": [
        {
          "id": "mosaic",
          "name": "不可逆马赛克（回退）",
          "status": "implemented",
          "description": "本地 FFmpeg 对每个框像素化，输出独立预览文件，不改原素材。"
        },
        {
          "id": "box",
          "name": "草稿遮挡块",
          "status": "implemented",
          "description": "草稿内纯色遮挡图层，可编辑但可移除，不能用于公开预览。"
        }
      ],
      "props": [
        {
          "name": "box",
          "type": "x,y,w,h",
          "default": "必填可重复",
          "description": "归一化人脸框，每处出现分别给框。"
        },
        {
          "name": "mode",
          "type": "enum",
          "default": "mosaic",
          "description": "mosaic（公开预览）或 box（内部草稿）。"
        },
        {
          "name": "block_size",
          "type": "number",
          "default": "18",
          "description": "马赛克像素块大小。"
        },
        {
          "name": "output",
          "type": "path",
          "default": "mosaic 必填",
          "description": "打码后的预览文件。"
        }
      ],
      "ai_usage": "给公开预览打码：对每个可识别人脸出现位置分别给出归一化框，用 mosaic 模式调用本地 FFmpeg 生成不可逆像素化预览文件，报告记录回退原因；草稿内可编辑遮挡用 box 模式但只能内部预览。",
      "examples": [
        "--box \"0.30,0.18,0.22,0.22\" --mode mosaic --output preview_redacted.mp4。",
        "分屏中同一张脸出现两次时给两个 --box。"
      ],
      "notes": [
        "回退能力：剪映草稿库不支持马赛克特效，mosaic 使用 FFmpeg 像素化并记录 fallback_reason。",
        "不内置人脸检测，需外部提供框；静态框覆盖全程。",
        "box 模式可逆，不得作为公开预览交付。"
      ],
      "docs": "../skills/privacy-mask/SKILL.md",
      "gallery": [
        {
          "src": "assets/privacy-mask/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/privacy-mask/manifest.json"
    },
    {
      "id": "progress-indicator",
      "name": "进度指示条",
      "category": "文字包装",
      "status": "ready",
      "summary": "进度条、章节进度和步骤进度：底条加填充条（原生纯色图层）与可选进度标签文字轨；支持静态进度和按章节分段进度。",
      "tags": [
        "进度条",
        "章节进度",
        "步骤进度",
        "进度"
      ],
      "native_first": true,
      "skill": "../skills/progress-indicator/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/progress-indicator/preview.mp4",
        "webm": "assets/progress-indicator/preview.webm",
        "poster": "assets/progress-indicator/preview.png",
        "live": "showcase/index.html?focus=progress-indicator"
      },
      "variants": [
        {
          "id": "static",
          "name": "静态进度",
          "status": "implemented",
          "description": "--progress 0-1 计算填充宽度与左对齐位置。"
        },
        {
          "id": "chapters",
          "name": "章节/步骤进度",
          "status": "implemented",
          "description": "--chapters 按章节分段填充并显示“标题（i/N）”标签。"
        }
      ],
      "props": [
        {
          "name": "progress",
          "type": "number",
          "default": "0.5",
          "description": "0-1 的进度值。"
        },
        {
          "name": "chapters",
          "type": "Chapter[]",
          "default": "无",
          "description": "章节表，传入时按章节分段进度。"
        },
        {
          "name": "position_y",
          "type": "number",
          "default": "0.86",
          "description": "进度条垂直位置。"
        },
        {
          "name": "color",
          "type": "color",
          "default": "#4DA3FF",
          "description": "填充条颜色。"
        }
      ],
      "ai_usage": "给这条视频加进度指示条：静态进度或章节分段进度，底条与填充条为原生纯色图层，标签为原生文字轨。先 --dry-run 检查填充宽度、位置与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--progress 0.65 --label \"已完成 65%\"。",
        "--chapters 章节表 生成章节进度与标签。"
      ],
      "notes": [
        "没有连续增长关键帧；静态进度或按章节分段跳变。",
        "底条/填充条为纯色图片图层。"
      ],
      "docs": "../skills/progress-indicator/SKILL.md",
      "gallery": [
        {
          "src": "assets/progress-indicator/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/progress-indicator/manifest.json"
    },
    {
      "id": "quote-card",
      "name": "金句 / 引用卡片",
      "category": "文字包装",
      "status": "ready",
      "summary": "在指定时间窗口展示金句/引用卡片：背景板（纯黑或图片）+ 强调线 + 原生金句文字轨 + 出处文字轨，文字不烘焙进背景图。",
      "tags": [
        "金句",
        "引用",
        "卡片",
        "强调",
        "原生文字轨"
      ],
      "native_first": true,
      "skill": "../skills/quote-card/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/quote-card/preview.mp4",
        "webm": "assets/quote-card/preview.webm",
        "poster": "assets/quote-card/preview.png",
        "live": "showcase/index.html?focus=quote-card"
      },
      "variants": [
        {
          "id": "solid-card",
          "name": "纯色底板",
          "status": "implemented",
          "description": "默认黑色半透明底板 + 黄色强调线。"
        },
        {
          "id": "image-card",
          "name": "图片底板",
          "status": "implemented",
          "description": "--background-image 用图片做卡片底板，文字保持独立。"
        },
        {
          "id": "attribution",
          "name": "出处",
          "status": "implemented",
          "description": "--attribution 生成独立出处文字轨。"
        }
      ],
      "props": [
        {
          "name": "quote / attribution",
          "type": "string",
          "default": "quote 必填",
          "description": "金句正文与出处。"
        },
        {
          "name": "start / end",
          "type": "seconds",
          "default": "0 / 视频结尾",
          "description": "展示时间窗。"
        },
        {
          "name": "position_y",
          "type": "number",
          "default": "0.0",
          "description": "卡片垂直位置。"
        },
        {
          "name": "background",
          "type": "color | image",
          "default": "#000000",
          "description": "底板颜色或图片。"
        }
      ],
      "ai_usage": "在指定时间窗给这条视频加金句卡片：背景板 + 强调线 + 原生金句文字轨 + 出处轨，文字不能烘焙进背景图。先 --dry-run 检查轨道和时间窗，确认后写入专用测试草稿。",
      "examples": [
        "用户说“2 到 6 秒弹出这句话”：--quote --attribution --start 2 --end 6。"
      ],
      "notes": [
        "静态卡片，不支持多色富文本。",
        "底板可继续在剪映调整位置与缩放。"
      ],
      "docs": "../skills/quote-card/SKILL.md",
      "gallery": [
        {
          "src": "assets/quote-card/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/quote-card/manifest.json"
    },
    {
      "id": "speed-ramp",
      "name": "原生变速节奏",
      "category": "画面强调",
      "status": "partial",
      "summary": "局部加速、慢放和关键动作强调：按时间窗切成多段，每段写入剪映原生 speed 与源素材范围，普通段保持 1.0 倍，不预渲染。",
      "tags": [
        "变速",
        "加速",
        "慢放",
        "节奏",
        "原生变速"
      ],
      "native_first": true,
      "skill": "../skills/speed-ramp/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/speed-ramp/preview.mp4",
        "webm": "assets/speed-ramp/preview.webm",
        "poster": "assets/speed-ramp/preview.png",
        "live": "showcase/index.html?focus=speed-ramp"
      },
      "variants": [
        {
          "id": "ramp",
          "name": "局部变速",
          "status": "implemented",
          "description": "0.25-4.0 倍速，可多个不重叠时间窗。"
        }
      ],
      "props": [
        {
          "name": "ramps",
          "type": "(start,end,speed)[]",
          "default": "必填",
          "description": "不重叠的变速时间窗。"
        },
        {
          "name": "duration",
          "type": "seconds",
          "default": "自动探测",
          "description": "源视频时长。"
        }
      ],
      "ai_usage": "给这条视频做局部加速/慢放：按时间窗切段并写入原生 speed，加速段目标时长=源时长/speed，普通段 1.0 倍，保留原声。先 --dry-run 检查 segments 与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--ramp \"2-4:2.0\" --ramp \"6-7:0.5\"。"
      ],
      "notes": [
        "实验性：原生 speed 结构已测试，需真实剪映确认变速画面与音调。",
        "时间窗不能重叠；不修改原素材。"
      ],
      "docs": "../skills/speed-ramp/SKILL.md",
      "gallery": [
        {
          "src": "assets/speed-ramp/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/speed-ramp/manifest.json"
    },
    {
      "id": "split-screen",
      "name": "二分屏",
      "category": "布局",
      "status": "ready",
      "summary": "通用 50:50 二分屏组件，支持上下或左右排列。默认有视频时视频放第一分区，口播字幕贴在主视频内部底部；另一侧文字板用于口播摘要或要点，默认黑色背景板，也可以使用图片做背景。",
      "tags": [
        "二分屏",
        "上下",
        "左右",
        "50:50",
        "视频",
        "图片",
        "文字",
        "原生裁剪"
      ],
      "native_first": true,
      "skill": "../skills/split-screen/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/split-screen/preview.mp4",
        "webm": "assets/split-screen/preview.webm",
        "poster": "assets/split-screen/preview.png",
        "live": "preview.html?spec=split-screen"
      },
      "gallery": [
        {
          "src": "assets/split-screen/preview.gif",
          "caption": "示意动画：主视频内口播字幕 + 另一侧静态摘要板"
        },
        {
          "src": "assets/split-screen/variants.png",
          "caption": "视频对视频、视频对文字、图片对文字"
        }
      ],
      "variants": [
        {
          "id": "video-video-same-source",
          "name": "同源视频对视频",
          "status": "implemented",
          "description": "同一原视频放两轨；上下方案已在真实剪映验收，左右方案通过本地草稿写入测试。"
        },
        {
          "id": "video-video",
          "name": "两个独立视频",
          "status": "implemented",
          "description": "两个视频分别进入第一、第二分区，可各自设置裁剪、位置和音量。"
        },
        {
          "id": "video-image",
          "name": "视频对图片",
          "status": "implemented",
          "description": "一个分区放视频，另一个分区放图片；图片作为剪映图片素材保留。"
        },
        {
          "id": "image-image",
          "name": "图片对图片",
          "status": "implemented",
          "description": "两个分区分别放图片，共用同一时长。"
        },
        {
          "id": "video-text",
          "name": "视频对口播内容板",
          "status": "implemented",
          "description": "口播字幕在主视频内部底部跟随时间切换；另一侧静态文字板展示由口播提炼的标题或要点。"
        },
        {
          "id": "image-text",
          "name": "图片对文字",
          "status": "implemented",
          "description": "图片作为一个分区，另一个分区显示用户提供的文字或根据口播/文案提炼的静态内容。"
        }
      ],
      "props": [
        {
          "name": "direction",
          "type": "enum",
          "default": "top-bottom",
          "description": "布局方向：top-bottom 或 left-right。"
        },
        {
          "name": "ratio",
          "type": "tuple",
          "default": "50:50",
          "description": "当前只支持两个等面积分区。"
        },
        {
          "name": "first / second",
          "type": "SplitPane | TextPane",
          "default": "必填",
          "description": "默认有视频时视频放 first（上/左）、图片或文字放 second（下/右）；无视频时图片放 first、文字放 second。"
        },
        {
          "name": "audio_source",
          "type": "enum",
          "default": "first",
          "description": "默认保留第一分区原声，第二分区静音。"
        },
        {
          "name": "crop_mode",
          "type": "enum",
          "default": "native-crop",
          "description": "优先写剪映原生 crop，不生成预裁代理。"
        },
        {
          "name": "captions",
          "type": "SpeechCaptions",
          "default": "跟随主视频",
          "description": "默认口播字幕贴在主视频分区内部底部；上下布局放在分区下沿，左右布局放在分区底部并限制行宽。"
        },
        {
          "name": "background",
          "type": "color | image path",
          "default": "#000000",
          "description": "另一侧文字内容板默认纯黑，也可以用图片作为背景板。"
        },
        {
          "name": "blocks",
          "type": "TextBlock[]",
          "default": "静态摘要",
          "description": "文字内容板展示静态标题、摘要或 2-4 条要点，默认不逐句跳动。"
        },
        {
          "name": "special_mode",
          "type": "TranscriptPane",
          "default": "关闭",
          "description": "只有用户明确要求把逐句字幕放在另一侧黑板时，才使用 TranscriptPane。"
        }
      ],
      "ai_usage": "用 SplitScreen 做 50:50 二分屏。默认素材顺序：有视频时，视频固定放 first（上/左），图片或文字放 second（下/右）；没有视频但有图片时，图片放 first、文字放 second；只有用户明确要求时才反转。默认内容习惯：只要存在主视频，口播字幕放在主视频内部最下方，不能自动挪到另一侧黑板；视频对视频时第一段为主视频、字幕只做一份；视频对图片时字幕留在视频内，不压图片；视频对文字时字幕仍在视频内，另一侧黑板显示由口播提炼的静态摘要或 2-4 条要点，不逐句跳动；图片对文字没有主视频时，文字板使用用户提供的文案或提炼内容。只有用户明确要求“把逐句字幕放到黑色内容板”时，才用 TranscriptPane 特殊模式。direction 可设为 top-bottom 或 left-right。公开演示中所有可识别人脸必须分别在每个出现位置打码。",
      "examples": [
        "用户只给一条视频并说“做二分屏”：默认上下 50:50，两条轨使用同一条视频。",
        "用户给一条视频和一张图片：视频默认在上/左，图片默认在下/右，不按传入顺序颠倒。",
        "两个视频做分屏：第一段为主视频，口播字幕放在第一段视频内部底部，只做一份。",
        "视频加图片：图片作为补充画面，口播字幕仍在主视频内部底部，不覆盖图片。",
        "视频加文字板：视频内部底部做口播字幕，另一侧黑色文字板显示由口播提炼的标题和静态要点。",
        "用户明确要求逐句字幕显示在黑色内容板：这时才用 TranscriptPane 特殊模式。",
        "用户要给两条视频做左右二分：direction=left-right，第一条放左侧，第二条放右侧。",
        "人物类分屏要让内容铺满区域，不用模糊侧边，除非完整显示比铺满更重要。",
        "公开演示中的分屏人像必须打码；同一原视频在上下两块各出现一次时，两处都要处理。",
        "测试时复用同一个组件测试草稿，不每次新建。"
      ],
      "notes": [
        "SplitScreen 接受两个独立 SplitPane，素材可以是视频或图片；同源视频只是一个便捷预设。",
        "上下同源方案已在真实剪映中验收；左右与视频对图片已通过本地草稿写入测试。",
        "SpeechCaptions 负责主视频内部底部的逐句口播字幕；TextPane 负责另一侧静态摘要或要点。",
        "TranscriptPane 只保留为“逐句字幕直接显示在黑色内容板”的显式特殊模式。",
        "剪映原生裁剪、位置和音量是默认实现路径。",
        "公开预览不得提交未打码的人物素材，详见 docs/PUBLIC_MEDIA_PRIVACY.md。"
      ],
      "docs": "../docs/NATIVE_FIRST.md",
      "manifest": "components/split-screen/manifest.json"
    },
    {
      "id": "step-card",
      "name": "步骤清单卡片",
      "category": "文字包装",
      "status": "ready",
      "summary": "1、2、3 步骤、清单和编号要点：每步一条原生纯色行底板加编号标题与可选说明文字轨，可带卡片标题。",
      "tags": [
        "步骤",
        "清单",
        "编号",
        "教程",
        "要点"
      ],
      "native_first": true,
      "skill": "../skills/step-card/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/step-card/preview.mp4",
        "webm": "assets/step-card/preview.webm",
        "poster": "assets/step-card/preview.png",
        "live": "showcase/index.html?focus=step-card"
      },
      "variants": [
        {
          "id": "steps",
          "name": "编号步骤",
          "status": "implemented",
          "description": "1-5 步，每步可带说明。"
        },
        {
          "id": "with-title",
          "name": "带卡片标题",
          "status": "implemented",
          "description": "--title 生成顶部标题轨。"
        }
      ],
      "props": [
        {
          "name": "steps",
          "type": "(title, detail)[]",
          "default": "必填",
          "description": "1-5 个步骤，detail 可省略。"
        },
        {
          "name": "title",
          "type": "string",
          "default": "无",
          "description": "卡片标题。"
        },
        {
          "name": "start / end",
          "type": "seconds",
          "default": "0 / 视频结尾",
          "description": "展示时间窗。"
        }
      ],
      "ai_usage": "给这条视频加编号步骤/清单卡片：每步一条纯色行底板加编号标题与说明原生文字轨。先 --dry-run 检查轨道与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--step \"写脚本|先定主题\" --step \"拍素材|注意收音\" --title \"三步搞定\"。"
      ],
      "notes": [
        "最多 5 步；每步底板与文字在独立轨道，避免同轨重叠。"
      ],
      "docs": "../skills/step-card/SKILL.md",
      "gallery": [
        {
          "src": "assets/step-card/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/step-card/manifest.json"
    },
    {
      "id": "summary-card",
      "name": "静态摘要卡片",
      "category": "文字包装",
      "status": "ready",
      "summary": "从口播稿或转写提炼静态标题、摘要和 2–4 条要点，生成黑色或图片背景板 + 原生文字轨的摘要卡片；文字始终是剪映原生文字轨，不烘焙进图片。",
      "tags": [
        "摘要",
        "要点",
        "标题",
        "黑板",
        "原生文字轨"
      ],
      "native_first": true,
      "skill": "../skills/summary-card/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/summary-card/preview.mp4",
        "webm": "assets/summary-card/preview.webm",
        "poster": "assets/summary-card/preview.png",
        "live": "showcase/index.html?focus=summary-card"
      },
      "variants": [
        {
          "id": "explicit",
          "name": "显式文案",
          "status": "implemented",
          "description": "--title / --summary / --point 2-4 条。"
        },
        {
          "id": "transcript-extract",
          "name": "转写提炼",
          "status": "implemented",
          "description": "标题取首句首分句、摘要取首句、要点取最长 2-4 句，不改写不新增。"
        },
        {
          "id": "image-background",
          "name": "图片背景板",
          "status": "implemented",
          "description": "--background-image 用图片做底板，文字仍是独立原生文字轨。"
        }
      ],
      "props": [
        {
          "name": "title / summary / points",
          "type": "string / string / string[]",
          "default": "从转写提炼",
          "description": "静态卡片文案；要点最多 4 条。"
        },
        {
          "name": "start / end",
          "type": "seconds",
          "default": "0 / 视频结尾",
          "description": "卡片展示时间窗。"
        },
        {
          "name": "background",
          "type": "color | image",
          "default": "#000000",
          "description": "默认纯黑背景板，也可用图片。"
        }
      ],
      "ai_usage": "用 summary-card 给这条口播做静态摘要卡：从口播转写或显式文案提炼标题、摘要和 2–4 条要点，生成黑色或图片背景板加独立原生文字轨；文字不能烘焙进背景图。先 --dry-run 检查轨道和校验报告，确认后写入专用测试草稿。",
      "examples": [
        "用户给标题和三条要点：--title --summary --point×3，先 --dry-run。",
        "只给口播转写：自动提炼标题/摘要/要点，人工确认后再写入。"
      ],
      "notes": [
        "静态卡片不逐句切换。",
        "纯色底板是 Resources 内图片素材，原生可调图层。"
      ],
      "docs": "../skills/summary-card/SKILL.md",
      "gallery": [
        {
          "src": "assets/summary-card/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/summary-card/manifest.json"
    },
    {
      "id": "transition",
      "name": "原生转场",
      "category": "画面强调",
      "status": "partial",
      "summary": "按切点把原视频切成多段，在每段末尾写入剪映原生转场（叠化/闪白/推近/滑动/模糊或任意内置中文转场名），最后一段不加。",
      "tags": [
        "转场",
        "切镜",
        "节奏",
        "叠化",
        "原生转场"
      ],
      "native_first": true,
      "skill": "../skills/transition/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/transition/preview.mp4",
        "webm": "assets/transition/preview.webm",
        "poster": "assets/transition/preview.png",
        "live": "showcase/index.html?focus=transition"
      },
      "variants": [
        {
          "id": "presets",
          "name": "转场预设",
          "status": "implemented",
          "description": "dissolve/flash_white/push/slide/blur 映射剪映中文转场名。"
        },
        {
          "id": "custom",
          "name": "任意内置转场",
          "status": "implemented",
          "description": "--type 直接传剪映内置中文转场名。"
        }
      ],
      "props": [
        {
          "name": "cuts",
          "type": "seconds[]",
          "default": "必填",
          "description": "切点秒数，逗号分隔。"
        },
        {
          "name": "type",
          "type": "string",
          "default": "dissolve",
          "description": "预设别名或剪映中文转场名。"
        },
        {
          "name": "transition_duration",
          "type": "seconds",
          "default": "剪映默认",
          "description": "转场时长。"
        }
      ],
      "ai_usage": "给这条视频做原生转场切镜：按切点切段，每段末尾写入剪映原生转场（默认叠化），最后一段不加。先 --dry-run 检查段数、转场类型与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--cuts 2,5 --type dissolve --transition-duration 0.5。"
      ],
      "notes": [
        "实验性：转场写入 materials.transitions 并通过结构测试，需真实剪映确认视觉效果。",
        "转场只加在段末。"
      ],
      "docs": "../skills/transition/SKILL.md",
      "gallery": [
        {
          "src": "assets/transition/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/transition/manifest.json"
    },
    {
      "id": "yanbo-three-color",
      "name": "烟波宋三色双轨字幕",
      "category": "主题与字幕",
      "status": "ready",
      "summary": "正文使用白字黑边，关键词在上方独立强调轨重复展示，整条成片最多使用亮蓝、朱红、暖黄三种强调色。",
      "tags": [
        "3:4",
        "3色",
        "烟波宋",
        "双轨字幕"
      ],
      "native_first": true,
      "preview": {
        "type": "image",
        "src": "assets/yanbo-three-color/contact_sheet.png"
      },
      "props": [
        {
          "name": "font",
          "type": "string",
          "default": "烟波宋",
          "description": "正文字体与强调词字体保持一致。"
        },
        {
          "name": "body_size",
          "type": "number",
          "default": "12",
          "description": "正文大小，白字黑边。"
        },
        {
          "name": "body_transform_y",
          "type": "number",
          "default": "-0.82",
          "description": "正文垂直位置，靠近底部但保留安全区。"
        },
        {
          "name": "emphasis_size",
          "type": "number",
          "default": "14",
          "description": "关键词重复展示时的字号。"
        },
        {
          "name": "emphasis_transform_y",
          "type": "number",
          "default": "-0.58",
          "description": "强调词位于正文上方。"
        },
        {
          "name": "palette",
          "type": "enum set",
          "default": "blue/red/yellow",
          "description": "亮蓝 #4DA3FF、朱红 #FF5A4A、暖黄 #FFD400。"
        },
        {
          "name": "animation",
          "type": "boolean",
          "default": "none",
          "description": "默认无动画，用户可在剪映里自行添加。"
        }
      ],
      "ai_usage": "用烟波宋三色双轨字幕处理这条视频：正文全部保留白字黑边，关键词在独立强调轨再说一遍，强调色最多蓝色、红色、黄色三种，不加动画。",
      "examples": [
        "关键词放在正文上方独立一层，正文不改色。",
        "蓝色用于数字和结果，红色用于冲突和情绪，黄色用于品牌、人名和主题。"
      ],
      "notes": [
        "实际剪映草稿中正文和强调词必须是两条独立文字轨。",
        "关键词不覆盖正文内容，只重复展示。"
      ],
      "docs": "../skills/ai-jianji/references/components.md",
      "manifest": "components/yanbo-three-color/manifest.json"
    },
    {
      "id": "zoom-emphasis",
      "name": "原生缩放强调",
      "category": "画面强调",
      "status": "partial",
      "summary": "在关键词、数字、结论时间窗写入剪映原生缩放（uniform_scale）与可选位置关键帧，其余片段保持原样；不预渲染成视频，原声保留。",
      "tags": [
        "缩放",
        "推近",
        "关键帧",
        "强调",
        "原生关键帧"
      ],
      "native_first": true,
      "skill": "../skills/zoom-emphasis/SKILL.md",
      "preview": {
        "type": "video",
        "src": "assets/zoom-emphasis/preview.mp4",
        "webm": "assets/zoom-emphasis/preview.webm",
        "poster": "assets/zoom-emphasis/preview.png",
        "live": "showcase/index.html?focus=zoom-emphasis"
      },
      "variants": [
        {
          "id": "focus-window",
          "name": "指定时间窗",
          "status": "implemented",
          "description": "--focus start-end[:scale[:x[:y]]] 可重复。"
        },
        {
          "id": "transcript-keywords",
          "name": "转写自动挑句",
          "status": "implemented",
          "description": "自动挑 number/result 类句子，--all-keywords 包含全部。"
        }
      ],
      "props": [
        {
          "name": "windows",
          "type": "ZoomWindow[]",
          "default": "必填",
          "description": "不重叠的缩放时间窗。"
        },
        {
          "name": "scale",
          "type": "number",
          "default": "1.12",
          "description": "推近倍数，必须 >= 1.0。"
        },
        {
          "name": "ramp / release",
          "type": "seconds",
          "default": "0.18 / 0.18",
          "description": "推近与回落时长。"
        }
      ],
      "ai_usage": "在关键词、数字或结论出现的时间窗给原视频做原生缩放/位置强调：普通段不变，强调段写入 uniform_scale 与可选 position 关键帧，保留原声。先 --dry-run 检查关键帧与校验报告，确认后写入专用测试草稿。",
      "examples": [
        "--focus \"2-4:1.15:0.08\"。",
        "--transcript 口播转写.json 自动挑数字/结论句。"
      ],
      "notes": [
        "实验性：关键帧已写入 common_keyframes 并通过结构测试，需真实剪映确认视觉效果。",
        "只做推近（scale>=1.0），时间窗不能重叠。"
      ],
      "docs": "../skills/zoom-emphasis/SKILL.md",
      "gallery": [
        {
          "src": "assets/zoom-emphasis/preview.gif",
          "caption": "示意动画：浏览器 Canvas 实时绘制后导出"
        }
      ],
      "manifest": "components/zoom-emphasis/manifest.json"
    }
  ]
};
