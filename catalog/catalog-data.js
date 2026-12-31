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
      "id": "stack-split",
      "name": "上下二分屏",
      "category": "布局",
      "status": "partial",
      "summary": "上下二分屏是一类布局，可组合视频、图片或文字。当前真正接入组件库并可自动写入剪映的是“同源视频对视频 5:5”变体；其他素材组合尚未接入。",
      "tags": [
        "上下分屏",
        "5:5",
        "原生裁剪",
        "可编辑"
      ],
      "native_first": true,
      "skill": "../skills/stack-split/SKILL.md",
      "preview": {
        "type": "image",
        "src": "assets/stack-split/5x5-native-crop.png"
      },
      "gallery": [
        {
          "src": "assets/stack-split/variants.png",
          "caption": "视频对视频、视频对文字、图片对文字"
        }
      ],
      "variants": [
        {
          "id": "video-video-same-source",
          "name": "同源视频对视频",
          "status": "tested",
          "description": "同一原视频放两轨，用原生裁剪和位置形成上下 5:5。"
        },
        {
          "id": "video-video",
          "name": "双视频对视频",
          "status": "planned",
          "description": "上方人物视频、下方屏幕或第二人物视频。"
        },
        {
          "id": "video-text",
          "name": "视频对文字",
          "status": "prototype",
          "description": "已有独立验证原型，但尚未接入正式组件与共享执行层。"
        },
        {
          "id": "image-text",
          "name": "图片对文字",
          "status": "planned",
          "description": "上方图片，下方说明内容。"
        }
      ],
      "props": [
        {
          "name": "direction",
          "type": "enum",
          "default": "top-bottom",
          "description": "当前为上下布局，左右布局复用相同结构。"
        },
        {
          "name": "ratio",
          "type": "tuple",
          "default": "50:50",
          "description": "上下高度比例，本示例为 960px / 960px。"
        },
        {
          "name": "top / bottom",
          "type": "Pane",
          "default": "必填",
          "description": "每个区域可放视频、图片或文字内容。"
        },
        {
          "name": "audio_source",
          "type": "enum",
          "default": "top",
          "description": "仅保留上方原声，下方视频静音。"
        },
        {
          "name": "crop_mode",
          "type": "enum",
          "default": "native-crop",
          "description": "优先写剪映原生 crop，不生成预裁代理。"
        }
      ],
      "ai_usage": "先检查用户素材：如果只有一条视频且没有提供图片、第二视频或文字内容，默认用 StackSplit.same_source_5x5 做同源上下 5:5 分屏；如果用户还提供了图片、第二视频或文字，就不能套用同源方案，而应选择对应分屏变体；当前尚未实现的变体必须明确说明，不得偷偷重复第一条视频。公开演示中所有可识别人脸必须分别在每个出现位置打码。",
      "examples": [
        "用户只给一条视频并说“做二分屏”：默认上下 5:5，两条轨使用同一条视频。",
        "用户给一条视频和一张图片：这是视频与图片的分屏，不能按同源视频处理。",
        "人物类分屏要让内容铺满区域，不用模糊侧边，除非完整显示比铺满更重要。",
        "公开演示中的分屏人像必须打码；同一原视频在上下两块各出现一次时，两处都要处理。",
        "测试时复用同一个组件测试草稿，不每次新建。"
      ],
      "notes": [
        "已整理为 StackSplit.same_source_5x5，并通过 LocalJianyingBackend 写入真实剪映草稿。",
        "当前只有同源视频对视频变体完成组件化；不能把它描述成所有上下二分屏都已支持。",
        "剪映原生裁剪、位置和音量是默认实现路径。",
        "公开预览不得提交未打码的人物素材，详见 docs/PUBLIC_MEDIA_PRIVACY.md。"
      ],
      "docs": "../docs/NATIVE_FIRST.md",
      "manifest": "components/stack-split/manifest.json"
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
