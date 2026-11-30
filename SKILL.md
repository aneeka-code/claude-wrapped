---
name: claude-wrapped
description: Make the user's "Claude Wrapped": their year in Claude Code as a holographic booster pack of stat cards. Produces an interactive click-through page (publishable as an artifact), a vertical video and a share image, all from the Claude Code logs already on their machine. Use when the user asks for their Claude Wrapped, AI Wrapped, year in Claude, year in review of their Claude usage, or wants to see or share their Claude Code stats.
---

# Claude Wrapped

Turns the Claude Code transcripts on this machine into a pack of seven holographic trading cards: tokens, top model, what it would have cost at API prices, what got built, working hours, catchphrase, and a persona card. The scripts do the counting and the drawing. Your job is to run them, make two small judgement calls with the user, and hand over the results.

Run every command from this skill's own folder (the one this file is in). Everything personal is written to `out/`, which is git-ignored.

**Start straight away with the user's own data, at step 1.** Do not build, open or show the sample first: `examples/` and `build.py --sample` hold made-up numbers for people developing this repo, and showing them makes it look like someone else's Wrapped. Do not open the preview image either. The first thing the user sees should be their own cards.

## Privacy rules (these matter more than the steps)

- The stats are read locally. Do not send `out/stats.json`, prompt text, file paths or project names to any outside service.
- `out/stats.json` contains phrases from the user's own prompts. Only the one catchphrase and up to three runner-up phrases the user agrees to may appear on a card.
- Never put client names, employer names, other people's names, secrets or project folder names on a card.
- Publishing the page as an artifact is fine (artifacts start private). Do not post or share anything anywhere else. The user shares it themselves.

## Steps

1. **Collect.** `python3 scripts/collect.py` (add a year, e.g. `python3 scripts/collect.py 2025`, if they want a different one). If it reports no usage, tell the user and stop.

2. **Pick the words.** Read `out/stats.json` and look at `top_phrases`. Choose the phrase that is most recognisably *them*: short, a bit funny, safe to show a stranger ("make sure", "one more thing", "why is it"). Skip filler ("need to", "want to") and anything sensitive. Pick up to three runners-up the same way. Then ask the user, in one go: what name to show on the cards (blank is fine), whether your catchphrase pick is right (offer two alternatives), and optionally a sign-off line. If you cannot ask, use your picks and no name, and say how to change them.

3. **Write `out/config.json`.** Copy the shape of `config.example.json`. All fields are optional:
   - `name`, `signoff`: shown on the cards and the final screen.
   - `phrase`, `also_said`: the catchphrase and runners-up. Each must appear in `top_phrases`.
   - `shipped`, `shipped_noun`: only if the user wants to list things they shipped this year (for example `["Billing revamp", "Search"]` with noun `"features"`). Leave out for the default Build Log card, which works for everyone, including people who spent the year on one project.
   - `full_year`: leave it out. Set `false` only if the user wants no estimated figures (see the caveats in the last step).
   - `overrides`: correct a stat the logs undercount, e.g. `{"commits": 1234}`. The logs only see `git commit` commands Claude ran in transcripts still on disk; if the user wants their true number, count it from their repos (`git rev-list --count --no-merges --since=YEAR-01-01 HEAD`) and put it here.
   - `copy`: override any joke or the opening hook. Keys are in the `COPY` block at the top of `template/wrapped.html`.

4. **Build.** `python3 scripts/build.py`. Read what it prints and sanity-check the numbers with the user's expectations (date range, top model). If it notes a model with no price, add that model to `pricing.json` and rebuild.

5. **Show the interactive page.** Open `out/wrapped.html` in their browser (`open`, `xdg-open` or `start`). If you have the Artifact tool, also publish `out/wrapped.artifact.html` with `capabilities: {"downloads": true}` and give them the link. It is private until they share it. The page has four buttons: play as video, start again, save image, save video.

6. **Render the video and image.** Before you start, tell the user in one line that the render takes about 20 minutes and is the last big step, so they know what you are doing. `npm install` once, then `node scripts/render.mjs`. It takes a while (it draws every frame at double size for sharpness; `--fast` is roughly three times quicker and still good). Output: `out/claude-wrapped-YEAR.mp4` (1080x1920, with sound) and `out/claude-wrapped-YEAR.png`. It needs Google Chrome and ffmpeg. If ffmpeg is missing, offer to install it, or run `node scripts/render.mjs --image` for the picture and point them at the page's "Save video" button instead.

7. **Check and hand over.** Look at the PNG yourself before you say it is done: text should not be clipped or overlapping. Then give the user the full paths of the page, video and image (offer to copy them to the Desktop), the headline numbers, and these caveats in plain words:
   - It covers Claude Code on this machine only, for the dates shown on the last screen.
   - Claude Code deletes detailed transcripts after `cleanupPeriodDays` (30 days by default) but keeps the list of prompts the user typed, with times, for much longer. So prompts, catchphrases, active days and streaks are exact for the whole year. Tokens for sessions whose transcript is gone are estimated: their working hours (known from the prompt times) multiplied by the tokens-per-hour of the sessions that survive. Cost, replies and lines are scaled to match. Estimates are rounded to two significant figures and marked on the page ("EST.", "~"). If `build.py` printed an `ESTIMATE:` line, tell the user the token figure is an estimate and give them the likely range it printed. `{"full_year": false}` in the config shows only what the transcripts prove.
   - Offer, do not just do it: setting `"cleanupPeriodDays": 400` in `~/.claude/settings.json` keeps a full year of transcripts, so next year's Wrapped is exact.
   - The dollar figure is what the same tokens would cost at API list prices, not what they paid.

   Then stop. Do not start extra checks, re-renders or tidy-ups unless the user asks.

## Changing things

- Different jokes, name or catchphrase: edit `out/config.json`, run `build.py` again, re-render.
- Different look: `template/wrapped.html` is one file. Colours are in `P`, card wording in `COPY` and `CARDS`.
- Any model runs this fine, because the scripts do the heavy lifting. Sonnet 5.5, or Opus 5.5 on low effort, is plenty.
