# The Margin Minute

A starter automation project for producing faceless, educational YouTube Shorts about economics and finance.

## Current behavior

- Selects a topic deterministically from `topics.json`.
- Uses Gemini to draft a short script and scene captions.
- Generates narration with the open-source Piper text-to-speech engine.
- Creates a vertical slideshow-style MP4 with FFmpeg.
- Saves the MP4, script, and metadata as a GitHub Actions artifact.
- Does **not** upload to YouTube by default.

## Setup

In GitHub, open **Settings → Secrets and variables → Actions → New repository secret** and add:

- `GEMINI_API_KEY`: a Google AI Studio API key.

You do not need YouTube credentials for the first dry run.

## Run a test

1. Open the repository's **Actions** tab.
2. Select **The Margin Minute – Build Preview**.
3. Choose **Run workflow**.
4. Wait for the workflow to finish.
5. Open the run and download the `margin-minute-preview` artifact.
6. Review the video and script before enabling any publishing.

The workflow also runs daily at 15:00 UTC. Scheduled runs will fail until `GEMINI_API_KEY` is added.

## YouTube publishing

YouTube upload is deliberately not implemented in this starter version. After the preview pipeline is tested and its output approved, the YouTube OAuth upload step can be added. Do not put API keys, OAuth tokens, or passwords in source files or commit them to GitHub.

## Costs

This uses GitHub Actions, Gemini, Piper, and FFmpeg. Actual costs depend on Gemini usage and your GitHub plan/usage. Check current pricing and usage limits; the $50/month target is a budget ceiling, not a guaranteed cost.
