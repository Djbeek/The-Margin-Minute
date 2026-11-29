"""Pure timing helpers shared by the Blender scene and zero-render tests."""


def scale_frame(frame, source_end, target_end):
    """Map a 1-based frame from a source timeline onto a target timeline.

    Both timelines include frame 1 and their respective final frame. Linear
    scaling preserves the relative timing of every animation keyframe.
    """
    if source_end < 2 or target_end < 2:
        raise ValueError("Timeline endpoints must be at least frame 2.")
    if frame < 1 or frame > source_end:
        raise ValueError(
            f"Source frame {frame} is outside the 1..{source_end} timeline."
        )
    if frame == 1:
        return 1
    if frame == source_end:
        return target_end
    return round(1 + (frame - 1) * (target_end - 1) / (source_end - 1))
