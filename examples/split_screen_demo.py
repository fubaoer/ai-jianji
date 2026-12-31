from pathlib import Path
from runpy import run_path


SKILL_RUNNER = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "split-screen"
    / "scripts"
    / "run.py"
)


if __name__ == "__main__":
    run_path(str(SKILL_RUNNER), run_name="__main__")
