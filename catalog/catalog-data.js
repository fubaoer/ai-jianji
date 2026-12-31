window.AI_JIANJI_CATALOG = {
  "schema_version": "ai-jianji/catalog@1",
  "project": {
    "name": "AI剪辑",
    "tagline": "给 AI 用的剪辑库",
    "repository": "https://github.com/fubaoer/ai-jianji"
  },
  "updated": "2026-12-31",
  "components": [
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
        "仓库演示头像和音效仅作示例，公开分发前应确认素材权利。"
      ],
      "docs": "../templates/follow-end-card/README.md",
      "manifest": "components/follow-end-card/manifest.json"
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
        "type": "image",
        "src": "assets/split-screen/5x5-native-crop.png"
      },
      "gallery": [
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
    }
  ]
};
