# 关注引导片尾

AI剪辑的模板展示标准片尾。模板预览和后续批量模板展示视频统一用这个组合收尾。

## 默认效果

- 720×1280，30fps，1.3 秒
- 纯黑背景
- 居中圆形头像和白色圆环
- 红色圆形加号约 0.13 秒后切换为白色圆形、红色对勾
- 两行黄色文字：
  - `关注我`
  - `学剪辑超简单`

## 调用

```python
from ai_jianji.compositions import FollowEndCard, render_follow_end_card

card = FollowEndCard(
    avatar_image=r"avatar.jpg",
    avatar_crop=(150, 80, 750, 680),
)

render_follow_end_card(
    card,
    "follow_end_card.mp4",
    audio_path="preview_audio.wav",
    contact_sheet_path="contact_sheet.png",
)
```

## 参数

- `avatar_image`：头像原图；可以使用方形照片或人物照
- `avatar_crop`：可选，原图像素裁切框 `(left, top, right, bottom)`
- `line1 / line2`：两行关注文案
- `duration / fps / width / height`：时长和画布
- `accent / text_color / background / ring_color`：颜色
- `plus_frames / transition_frames`：加号停留与切换动画时长
- `audio_path`：可选，短音效或音乐尾音

## 许可提醒

`assets/avatar.jpg` 与 `assets/preview_audio.wav` 仅作当前项目演示。仓库公开或对外分发模板前，应替换为已确认可再分发的头像和音频素材。
