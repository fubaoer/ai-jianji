from __future__ import annotations

from pathlib import Path

from ai_jianji.compositions import FollowEndCard, render_follow_end_card


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    template = root / "templates" / "follow-end-card"
    output = root / "build" / "follow_end_card.mp4"
    contact_sheet = root / "build" / "follow_end_card_contact_sheet.png"
    card = FollowEndCard(
        avatar_image=str(template / "assets" / "avatar.jpg"),
        avatar_crop=(150, 80, 750, 680),
    )
    result = render_follow_end_card(
        card,
        output,
        audio_path=template / "assets" / "preview_audio.wav",
        contact_sheet_path=contact_sheet,
    )
    print(result)
    print(contact_sheet)


if __name__ == "__main__":
    main()
