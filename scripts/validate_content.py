"""Fast, zero-render content checks for In This Town episode assets."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_WORDS, MAX_WORDS = 75, 115


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"FAIL {path.name}: {exc}") from exc


def check_episode(episode, label):
    title = episode.get("title", "").strip()
    narration = episode.get("narration", "").strip()
    if not title or not narration:
        raise SystemExit(f"FAIL {label}: title or narration is empty")
    if not narration.lower().startswith(title.rstrip(".").lower()):
        raise SystemExit(f"FAIL {label}: narration must open with its episode title/rule")
    words = re.findall(r"\b[\w’'-]+\b", narration)
    if not MIN_WORDS <= len(words) <= MAX_WORDS:
        raise SystemExit(
            f"FAIL {label}: {len(words)} words; target is {MIN_WORDS}-{MAX_WORDS}"
        )
    if not re.search(r"[.!?][\"'’)]?$", narration):
        raise SystemExit(f"FAIL {label}: narration has no terminal punctuation")
    return len(words)


def main():
    pilot = load(ROOT / "scripts.json")
    if not isinstance(pilot, list) or not pilot:
        raise SystemExit("FAIL scripts.json: expected a non-empty episode list")
    for index, episode in enumerate(pilot, 1):
        count = check_episode(episode, f"pilot #{index}")
        print(f"PASS pilot #{index}: {count} words")

    season = load(ROOT / "season_one_scripts.json")
    episodes = season.get("episodes") if isinstance(season, dict) else None
    if not isinstance(episodes, list) or len(episodes) != 10:
        raise SystemExit("FAIL season_one_scripts.json: expected exactly 10 episodes")
    titles = [episode.get("title", "").strip().lower() for episode in episodes]
    if len(set(titles)) != len(titles):
        raise SystemExit("FAIL season_one_scripts.json: duplicate episode titles")
    for index, episode in enumerate(episodes, 1):
        count = check_episode(episode, f"season episode #{index}")
        print(f"PASS season episode #{index}: {count} words")
    print("CONTENT VALIDATION PASSED")


if __name__ == "__main__":
    main()
