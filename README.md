# In This Town
An original short-form animated storytelling channel built around one absurd rule per video.

## First pilot
**In This Town, Every Sound Gets Twice as Loud.**

The videos use original block-character 3D animation rendered in Blender, Kokoro ONNX narration, and FFmpeg captions/encoding. The style is Roblox-inspired, but no Roblox game assets, avatars, or third-party footage are used.

## Render an episode
1. Open GitHub Actions.
2. Choose **In This Town - Animated Short**.
3. Pushes to **in-this-town** automatically create a safe sampled preview of the pilot.
4. To render a different episode or create the final video, open Actions and choose **Run workflow**.
5. Select **pilot** or **season-1-episode-1** through **season-1-episode-10**.
6. Choose **preview** first; choose **full** only after the preview is approved.
7. Download the matching artifact and review the actual MP4 before publishing.

The pilot remains the default. Season One scripts are selected from `season_one_scripts.json`. Push-triggered runs always use the safe preview mode; full video rendering is manual.

No paid generation API or key is required. GitHub Actions usage is subject to free-tier limits. No view count can be guaranteed.
