---
name: split-screen
description: 用剪映原生媒体轨生成 50:50 二分屏草稿，支持上下或左右排列、同一条视频复用、两个独立视频或视频与图片组合。用户要把两个媒体素材并排展示时使用；当前不用于文字内容区或非 50:50 比例。
---

# 二分屏

`SplitScreen` 用一个通用组件描述两个媒体分区。`direction=top-bottom` 表示上下，`left-right` 表示左右。两个 `SplitPane` 可以引用同一条视频，也可以分别引用不同视频或图片。

## 素材判断

- 默认顺序：有视频时，视频固定放在第一分区（上或左），图片或文字放在第二分区
  （下或右）；没有视频但有图片时，图片放第一分区，文字放第二分区。用户明确指定相反顺序时，
  才按用户指定顺序调整。
- 只提供一条视频，没有图片、第二视频或文字：默认同源、上下 50:50。
- 提供两个独立视频：第一条视频作为 `first`，第二条作为 `second`，不能复制第一条视频。
- 提供视频和图片：视频固定作为 `first`，图片固定作为 `second`。
- 提供图片和文字：图片固定作为 `first`，文字固定作为 `second`；当前文字 Pane 尚未接入。
- 提供两个图片：先提供的图片作为 `first`，另一张作为 `second`，并显式确定统一时长。
- 用户要求视频对文字或图片对文字：当前文字 Pane 尚未接入，停止并说明，不伪造实现。

## 执行前读取

1. 参数清单：`catalog/components/split-screen/manifest.json`
2. 原生优先规则：`docs/NATIVE_FIRST.md`
3. 测试草稿规则：`docs/TEST_DRAFT_POLICY.md`

## 需要的信息

- 第一分区素材的本地绝对路径
- 第二分区素材的本地绝对路径；同源模式只给一条视频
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

3. 检查 dry-run 报告：

   - 上下模式：第一分区 `y=0.5`，第二分区 `y=-0.5`
   - 左右模式：第一分区 `x=-0.5`，第二分区 `x=0.5`
   - 默认第一分区保留声音、第二分区静音，可在确认后调整音量参数
   - 两轨均有原生裁剪
   - 校验器没有 error
   - 两个来源路径符合用户实际提供的素材

4. 真实写入前确认剪映已完全退出。只有目标草稿已存在且明确属于专用测试草稿时，才加
   `--replace-existing`；后端会先备份。
5. 如果目标专用测试草稿已被新版剪映加密，先向用户说明，获得确认后才加
   `--replace-encrypted-test-draft`。不要尝试解密。
6. 写入后重新打开剪映，确认两条轨可以分别选中，并能继续调整裁剪、位置和缩放。
7. 新建草稿如果未出现在剪映首页，按剪映正常机制重启刷新，不直接改
   `root_meta_info.json`。

## 公开预览

公开截图、视频或 README 图片中的人脸必须逐处打码。同源分屏中同一张脸出现两次时，两处都要处理。

## 验证

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

必须通过 `tests/test_split_screen.py` 和 `tests/test_jianying_local.py`。
