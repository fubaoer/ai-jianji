---
name: stack-split
description: 用同一条视频生成剪映原生上下 5:5 分屏草稿；当用户要求人物上下分屏、同源视频双画面或上下两个相同人物区域时使用。当前不用于左右分屏、两个不同视频或视频对文字布局。
---

# 同源视频上下 5:5 分屏

这个 Skill 把一个完整原视频放入上下两条剪映视频轨。两轨都引用原素材，使用剪映原生裁剪和位置，不生成预裁代理视频。

## 先判断素材

- 用户只提供一条视频，没有图片、第二视频或文字内容：默认按本 Skill 做同源上下 5:5。
- 用户同时提供图片、第二视频或文字内容：这属于“视频对图片”“双视频对视频”或
  “视频对文字”等独立变体，不能调用同源方案，也不能把第一条视频复制两遍来代替。
- 当前除同源视频对视频外，其他变体尚未接入共享执行层；遇到这些请求应如实说明缺失能力。

## 能力边界

- 当前已验证：9:16 同源视频、上下 5:5、1080×1920、30fps。
- 上方视频默认保留原声，下方视频默认静音。
- 不处理左右分屏、双独立视频、视频对图片、视频对文字或字幕包装。
- 对 3:4、16:9 或其他画幅，不得直接套用当前裁剪常量；需先另做布局参数和真实验证。

## 执行前读取

1. 机器参数清单：`catalog/components/stack-split/manifest.json`
2. 原生优先规则：`docs/NATIVE_FIRST.md`
3. 测试草稿规则：`docs/TEST_DRAFT_POLICY.md`

## 需要的信息

向用户收集：

- 原视频的本地绝对路径
- 本机剪映的 `JianyingPro Drafts` 根目录
- 目标草稿名

不要猜测或擅自替换目标草稿。只有用户明确要求更新专用测试草稿时，才允许覆盖；覆盖前必须备份。

## 工作流

1. 确认素材存在，并确认用户要的是同一条视频的上下 5:5 分屏。
2. 先检查剪映是否正在运行。需要用户先完全退出剪映，再写入磁盘草稿。
3. 先运行校验模式，不修改剪映：

```powershell
.venv\Scripts\python.exe skills\stack-split\scripts\run.py `
  --source "<原视频绝对路径>" `
  --drafts-root "<JianyingPro Drafts 绝对路径>" `
  --project-name "<目标草稿名>" `
  --dry-run `
  --report "build\stack-split-plan.json"
```

4. 检查报告：

   - 两条视频轨分别为 `上方人物-裁剪` 和 `下方人物-裁剪`
   - 上方 `transform.y=0.5`、音量 1.0
   - 下方 `transform.y=-0.5`、音量 0.0
   - 两轨裁剪范围一致
   - 校验器无 error

5. 确认剪映退出后执行真实写入。只有在目标草稿已经存在且明确属于专用测试草稿时，才加入
   `--replace-existing`：

```powershell
.venv\Scripts\python.exe skills\stack-split\scripts\run.py `
  --source "<原视频绝对路径>" `
  --drafts-root "<JianyingPro Drafts 绝对路径>" `
  --project-name "<目标草稿名>" `
  --replace-existing `
  --report "build\stack-split-result.json"
```

6. 如果目标专用测试草稿已被新版剪映加密，先向用户说明，并仅在获得确认后增加：

```text
--replace-encrypted-test-draft
```

7. 写入后重新打开剪映检查：

   - 草稿可以正常打开
   - 时间线有上下两条独立视频轨
   - 两条轨能分别选中
   - 位置、缩放和原生裁剪仍可调整

新建草稿如果尚未出现在剪映首页，按其正常缓存机制重启剪映刷新列表；不要直接改全局
`root_meta_info.json`。

## 公开预览

公开截图、视频或 README 图片中的人脸必须逐处打码。同源上下分屏中同一张脸出现两次时，两处都要处理。

## 验证

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

必须通过 `tests/test_stack_split.py` 和 `tests/test_jianying_local.py`。
