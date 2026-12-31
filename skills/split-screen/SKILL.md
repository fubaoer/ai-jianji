---
name: split-screen
description: 用剪映原生轨道生成 50:50 二分屏草稿，支持上下或左右排列，视频、图片、文字分区可以自由组合；文字分区默认使用视频口播逐句同步，背景默认纯黑，也可使用图片做背景板。当前不用于非 50:50 比例。
---

# 二分屏

`SplitScreen` 用一个通用组件描述两个分区。`direction=top-bottom` 表示上下，`left-right` 表示左右。`SplitPane` 承载视频或图片，`TranscriptPane` 承载按时间同步的口播文字，`TextPane` 仅承载用户明确要求的固定标题或摘要。

## 素材判断

- 默认顺序：有视频时，视频固定放在第一分区（上或左），图片或文字放在第二分区
  （下或右）；没有视频但有图片时，图片放第一分区，文字放第二分区。用户明确指定相反顺序时，
  才按用户指定顺序调整。
- 只提供一条视频，没有图片、第二视频或文字：默认同源、上下 50:50。
- 提供两个独立视频：第一条视频作为 `first`，第二条作为 `second`，不能复制第一条视频。
- 提供视频和图片：视频固定作为 `first`，图片固定作为 `second`。
- 提供图片和文字：图片固定作为 `first`，文字固定作为 `second`。
- 提供两个图片：先提供的图片作为 `first`，另一张作为 `second`，并显式确定统一时长。
- 提供视频或图片并要求文字分区：默认用该视频口播生成 `TranscriptPane`；有口播稿时稿件定文字、转写定时间，没有稿子时先做本地语音识别。
- 视频没有可识别口播且用户没有提供口播稿时，先说明缺失文字来源；不要擅自放标题或空文字。
- 只有用户明确要求“放标题、摘要或固定文案”时，才用 `TextPane` 静态文字块；此时可用 `--text`。
- 用户说明“图片只是背景板”：把该图片作为口播文字 `TranscriptPane` 的背景图片，不要再增加第三个分区。
- 文字必须保持独立原生文字轨，不能直接烧录到黑色背景板或背景图片里。

## 执行前读取

1. 参数清单：`catalog/components/split-screen/manifest.json`
2. 原生优先规则：`docs/NATIVE_FIRST.md`
3. 测试草稿规则：`docs/TEST_DRAFT_POLICY.md`

## 需要的信息

- 第一分区素材的本地绝对路径
- 第二分区素材的本地绝对路径；同源模式只给一条视频
- 文字内容、字号、颜色、描边和字体；当前 CLI 支持的默认字体为剪映内置“烟波宋”
- 文字背景：默认纯黑，也可以提供背景图片和裁剪范围
- 口播转写 JSON（包含 `segments`，每段有 `start`、`end`、`text`）；用户给稿时先按音频对齐后再生成
- 布局方向：`top-bottom` 或 `left-right`
- 剪映 `JianyingPro Drafts` 根目录
- 目标草稿名

默认裁剪和位移是为当前竖屏人物素材验证的 50:50 预设。素材构图不匹配时，通过
`--first-crop` 和 `--second-crop` 传入 `left,top,right,bottom` 归一化裁剪值，
不要假装自动裁剪已经理解人物位置。

## 工作流

1. 先判断素材组合和布局方向，再选择同源或独立素材模式。
2. 先运行 `--dry-run`。这一步不修改剪映，也不需要关闭剪映：

同源上下：

```powershell
.venv\Scripts\python.exe skills\split-screen\scripts\run.py `
  --source "<视频绝对路径>" `
  --direction top-bottom `
  --drafts-root "<JianyingPro Drafts>" `
  --project-name "<目标草稿名>" `
  --dry-run
```

独立素材左右：

```powershell
.venv\Scripts\python.exe skills\split-screen\scripts\run.py `
  --first "<左方视频或图片>" `
  --second "<右方视频或图片>" `
  --direction left-right `
  --drafts-root "<JianyingPro Drafts>" `
  --project-name "<目标草稿名>" `
  --dry-run
```

视频 + 口播文字（默认）：

```powershell
.venv\Scripts\python.exe skills\split-screen\scripts\run.py `
  --first "<视频绝对路径>" `
  --transcript "<口播转写.json>" `
  --direction top-bottom `
  --text-size 10 `
  --text-color "#FFFFFF" `
  --drafts-root "<JianyingPro Drafts>" `
  --project-name "<目标草稿名>" `
  --dry-run
```

只有用户明确要求标题或固定文案时，才使用静态 `--text "<文字内容>"`，不要把它作为口播落地的默认。

文字背景使用用户图片：

```powershell
.venv\Scripts\python.exe skills\split-screen\scripts\run.py `
  --first "<视频或图片路径>" `
  --text "<文字内容>" `
  --text-background "<背景图片绝对路径>" `
  --text-background-crop "0,0.0555556,1,0.9444444" `
  --direction top-bottom `
  --drafts-root "<JianyingPro Drafts>" `
  --project-name "<目标草稿名>" `
  --dry-run
```

3. 检查 dry-run 报告：

   - 上下模式：第一分区 `y=0.5`，第二分区 `y=-0.5`
   - 左右模式：第一分区 `x=-0.5`，第二分区 `x=0.5`
   - 默认第一分区保留声音、第二分区静音，可在确认后调整音量参数
   - 两轨均有原生裁剪
   - 口播模式包含 `文字背景板` 和 `口播文字` 轨，片段数与转写句数一致
   - 每条口播片段有独立起止时间，且不重叠
   - 黑色背景板由后端写入草稿 `Resources`，不是临时外部文件
   - 用户图片作为背景板时，图片仍在独立背景层，文字不烘焙进图片
   - 校验器没有 error
   - 两个来源路径符合用户实际提供的素材

4. 真实写入前确认剪映已完全退出。只有目标草稿已存在且明确属于专用测试草稿时，才加
   `--replace-existing`；后端会先备份。
5. 如果目标专用测试草稿已被新版剪映加密，先向用户说明，获得确认后才加
   `--replace-encrypted-test-draft`。不要尝试解密。
6. 如果用户允许界面验证，再重新打开剪映检查背景板、文字轨和媒体分区；默认由用户在方便时打开，
   不主动抢占前台。
7. 新建草稿如果未出现在剪映首页，按剪映正常机制重启刷新，不直接改
   `root_meta_info.json`。

## 公开预览

公开截图、视频或 README 图片中的人脸必须逐处打码。同源分屏中同一张脸出现两次时，两处都要处理。

## 验证

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

必须通过 `tests/test_split_screen.py` 和 `tests/test_jianying_local.py`。

当前限制：只支持 50:50；CLI 的 `--transcript` 读取已生成的带时间戳 JSON。
Skill 在缺少转写时应先调用本机语音识别生成该 JSON，再执行 dry-run。
