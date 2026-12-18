"""Keep regenerated measurements apart from published snapshots."""
from pathlib import Path


def rerun(original):
    directory = Path(__file__).parent / "evaluation" / "reruns"
    directory.mkdir(exist_ok=True)
    return directory / Path(original).name
