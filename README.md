# In This Town
An original short-form animated storytelling channel built around one absurd rule per video.

## First pilot
**In This Town, Every Sound Gets Twice as Loud.**

The videos use original block-character 3D animation rendered in Blender, Kokoro ONNX narration, and FFmpeg captions/encoding. The style is Roblox-inspired, but no Roblox game assets, avatars, or third-party footage are used.

## Render an episode
1. Open GitHub Actions.
2. Choose **In This Town - Animated Short**.
3. Select branch **in-this-town**, then **Run workflow**.
4. Choose **pilot** to reproduce the original pilot, or select **season-1-episode-1** through **season-1-episode-10**.
5. Download the matching **in-this-town-[episode ID]** artifact.
6. Review the MP4 before publishing.

The pilot remains the default. Season One scripts are selected from `season_one_scripts.json`; the workflow does not render automatically on pushes.

No paid generation API or key is required. GitHub Actions usage is subject to free-tier limits. No view count can be guaranteed.
