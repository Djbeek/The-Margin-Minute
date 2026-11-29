"""Narration-scaled hard-cut camera plan for the In This Town pilot.

The source timeline is 40 seconds at 24 fps. Shot spacing stays between
2 and 4 seconds, matching the channel's visual pacing standard.
"""
from src.timeline import scale_frame

BASELINE_END = 960
MIN_SHOT_FRAMES = 48
MAX_SHOT_FRAMES = 96

CAMERA_PRESETS = {
    "establishing": ((0.0, -15.0, 6.1), (0.0, 0.8, 2.25), 48),
    "hero_close": ((-1.0, -7.4, 3.2), (-0.7, -2.2, 2.0), 58),
    "neighbor_close": ((2.1, -7.0, 3.2), (2.0, -1.2, 2.1), 60),
    "door_detail": ((-5.7, -7.0, 3.6), (-3.0, -1.0, 1.4), 52),
    "town_wide": ((0.0, -13.0, 5.2), (0.0, 0.8, 2.2), 45),
    "meter_detail": ((4.3, -5.5, 3.9), (4.7, 1.7, 2.4), 52),
    "soundwave_close": ((0.0, -7.0, 3.8), (0.0, -1.65, 2.2), 58),
    "party_close": ((0.0, -7.6, 3.4), (0.4, -2.2, 2.0), 58),
    "party_wide": ((0.0, -13.0, 5.8), (0.0, -1.2, 2.4), 44),
}

# Each tuple is (source frame, camera preset). Reusing a preset keeps
# character framing consistent while the marker creates a true hard cut.
SHOT_CUTS = (
    (1, "establishing"),
    (80, "hero_close"),
    (160, "neighbor_close"),
    (230, "door_detail"),
    (310, "town_wide"),
    (390, "meter_detail"),
    (470, "soundwave_close"),
    (560, "hero_close"),
    (650, "neighbor_close"),
    (740, "party_close"),
    (810, "party_wide"),
    (880, "party_close"),
)


def validate_shot_plan(cuts=SHOT_CUTS, source_end=BASELINE_END):
    """Reject missing cameras, unordered cuts, or pacing outside 2–4 seconds."""
    if source_end < 2 or not cuts:
        raise ValueError("Shot plan requires a non-empty timeline of at least 2 frames.")
    frames = [frame for frame, _ in cuts]
    if frames[0] != 1:
        raise ValueError("Shot plan must begin at frame 1.")
    if frames != sorted(set(frames)):
        raise ValueError("Shot cut frames must be strictly increasing and unique.")
    if frames[-1] >= source_end:
        raise ValueError("Final shot cut must occur before the timeline ends.")
    for _, camera_name in cuts:
        if camera_name not in CAMERA_PRESETS:
            raise ValueError(f"Unknown camera preset: {camera_name}")
    gaps = [right - left for left, right in zip(frames, frames[1:])]
    gaps.append(source_end - frames[-1])
    if any(gap < MIN_SHOT_FRAMES or gap > MAX_SHOT_FRAMES for gap in gaps):
        raise ValueError(
            f"Shot spacing must remain between {MIN_SHOT_FRAMES} and "
            f"{MAX_SHOT_FRAMES} frames; found {gaps}."
        )
    return True


def scaled_shot_plan(target_end, source_end=BASELINE_END):
    """Return (target_frame, camera_name) cuts on the narration-sized timeline."""
    validate_shot_plan(source_end=source_end)
    if target_end < 2:
        raise ValueError("Target timeline must contain at least 2 frames.")
    mapped = [
        (scale_frame(frame, source_end, target_end), camera_name)
        for frame, camera_name in SHOT_CUTS
    ]
    mapped_frames = [frame for frame, _ in mapped]
    gaps = [right - left for left, right in zip(mapped_frames, mapped_frames[1:])]
    gaps.append(target_end - mapped_frames[-1])
    if mapped_frames[0] != 1 or len(mapped_frames) != len(set(mapped_frames)):
        raise ValueError("Scaled shot cuts collapsed or lost the opening frame.")
    if any(gap < MIN_SHOT_FRAMES or gap > MAX_SHOT_FRAMES for gap in gaps):
        raise ValueError(
            f"Scaled shot spacing must remain between {MIN_SHOT_FRAMES} and "
            f"{MAX_SHOT_FRAMES} frames; found {gaps}."
        )
    return mapped
