"""Load a selected In This Town episode without changing the pilot default."""
import json
import re
from pathlib import Path

EPISODE_IDS = ("pilot",) + tuple(f"season-1-episode-{number}" for number in range(1, 11))


def load_episode(root, episode_id="pilot"):
    """Return a normalized episode dictionary for the requested production ID."""
    root = Path(root)
    if episode_id == "pilot":
        records = json.loads((root / "scripts.json").read_text(encoding="utf-8"))
        if not isinstance(records, list) or not records:
            raise ValueError("scripts.json must contain at least one pilot episode.")
        episode = dict(records[0])
    else:
        match = re.fullmatch(r"season-1-episode-(\\d+)", str(episode_id))
        if not match:
            raise ValueError(f"Unknown episode ID: {episode_id!r}")
        number = int(match.group(1))
        season = json.loads((root / "season_one_scripts.json").read_text(encoding="utf-8"))
        episodes = season.get("episodes") if isinstance(season, dict) else None
        if not isinstance(episodes, list) or number < 1 or number > len(episodes):
            raise ValueError(f"Episode ID {episode_id!r} does not exist in Season One.")
        source = episodes[number - 1]
        episode = {
            "title": source.get("title", ""),
            "narration": source.get("narration", ""),
            "sources": [],
        }

    if not episode.get("title", "").strip():
        raise ValueError(f"Episode {episode_id!r} has no title.")
    if not episode.get("narration", "").strip():
        raise ValueError(f"Episode {episode_id!r} has no narration.")
    episode["episode_id"] = episode_id
    episode["sources"] = episode.get("sources", [])
    return episode


def output_filename(title):
    """Create a stable, filesystem-safe MP4 name from an episode title."""
    title = str(title).strip()
    if title.lower().startswith("in this town"):
        title = title[len("in this town"):]
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "episode"
    return f"in-this-town-{slug}.mp4"
