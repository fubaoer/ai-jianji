import unittest

from ai_jianji import (
    Canvas,
    Caption,
    Cue,
    KeywordCue,
    KeywordEmphasis,
    TimelineBuilder,
    Video,
    execute_jianying_plan,
    to_jianying_plan,
)


class FakeBackend:
    def __init__(self) -> None:
        self.calls = []

    def create_project(self, payload):
        self.calls.append(("create_project", payload))
        return {"created": payload["name"]}

    def add_video(self, payload):
        self.calls.append(("add_video", payload))

    def add_audio(self, payload):
        self.calls.append(("add_audio", payload))

    def add_text(self, payload):
        self.calls.append(("add_text", payload))

    def save(self, payload):
        self.calls.append(("save", payload))
        return {"draft": payload["project_name"]}


class JianyingAdapterTests(unittest.TestCase):
    def make_timeline(self):
        return (
            TimelineBuilder("剪映适配测试", Canvas(1080, 1440, 30))
            .add(Video("source.mp4"))
            .add(Caption((Cue("b1", "正文", 0.0, 2.0),)))
            .add(KeywordEmphasis((KeywordCue("k1", "正文", 0.0, 2.0, "red"),)))
            .build(duration=3.0)
        )

    def test_plan_and_execute(self) -> None:
        plan = to_jianying_plan(self.make_timeline(), project_name="新草稿")
        kinds = [operation.kind for operation in plan.operations]
        self.assertEqual(kinds[0], "create_project")
        self.assertEqual(kinds[-1], "save")
        self.assertIn("add_video", kinds)
        self.assertEqual(kinds.count("add_text"), 2)

        backend = FakeBackend()
        result = execute_jianying_plan(plan, backend)
        self.assertEqual(result["project"], {"created": "新草稿"})
        self.assertEqual(result["saved"], {"draft": "新草稿"})
        self.assertEqual(len(backend.calls), len(plan.operations))


if __name__ == "__main__":
    unittest.main()
