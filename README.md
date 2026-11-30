# Claude Wrapped

Your year in Claude Code, as a booster pack of holographic trading cards.

> **AI assistants:** if you were asked to make someone's Claude Wrapped, follow [SKILL.md](SKILL.md) step by step, starting with their own data.

Rip the pack open and every stat is a card you can tilt: tokens, your most valuable model, what it would have cost at API prices, what you built, your working hours, your catchphrase, and one holo-rare persona card.

![Four frames from a Claude Wrapped made with sample data](examples/preview.png)

*(Preview made with made-up numbers. Yours will use your own.)*

You get three things:

- **An interactive page** you click through (and can publish as a Claude artifact to share).
- **A vertical video** (1080x1920, 50 seconds, with sound) for LinkedIn, Reels, Shorts or TikTok.
- **A share image** of your full set.

Everything is worked out on your own machine from the Claude Code logs already on it. Nothing is uploaded.

## Make yours

You need [Claude Code](https://claude.com/claude-code), Python 3, Node 18+ and Google Chrome. For the video you also need [ffmpeg](https://ffmpeg.org) (`brew install ffmpeg`).

**Option 1: install it as a skill**

```bash
git clone https://github.com/aneeka-code/claude-wrapped ~/.claude/skills/claude-wrapped
```

Then open Claude Code and say: **make my Claude Wrapped**

**Option 2: just point Claude at it**

Paste this into Claude Code:

```
Clone https://github.com/aneeka-code/claude-wrapped and follow its SKILL.md to make my Claude Wrapped.
```

Claude counts your stats, asks you what name and catchphrase to put on the cards, builds the page, and renders the video. Any model works because the scripts do the heavy lifting. Sonnet 5.5, or Opus 5.5 on low effort, is plenty.

## Or run it by hand

```bash
python3 scripts/collect.py        # reads ~/.claude/projects, writes out/stats.json
python3 scripts/build.py          # writes out/wrapped.html (open it in a browser)
npm install
node scripts/render.mjs           # writes out/claude-wrapped-2026.mp4 and .png
```

Options:

| Command | What it does |
|---|---|
| `python3 scripts/collect.py 2025` | A different year |
| `node scripts/render.mjs --fast` | Quicker render, slightly softer |
| `node scripts/render.mjs --image` | Just the share image, no ffmpeg needed |

No ffmpeg? The page has a **Save video** button that records it in your browser.

## Make it yours

Copy `config.example.json` to `out/config.json` and change what you like. Every field is optional.

| Field | What it changes |
|---|---|
| `name`, `signoff` | Your name on the cards, and a sign-off on the last screen |
| `phrase`, `also_said` | Your catchphrase and runners-up (they have to be things you actually typed a lot) |
| `shipped`, `shipped_noun` | A list of things you shipped. Without it you get the Build Log card: commits, lines written and what Claude spent its time doing |
| `copy` | Your own jokes and opening line |
| `full_year` | `false` to turn off the full-year estimate and show only the months with transcripts |
| `overrides` | Correct a number you know better than the logs do, for example `{"commits": 1234}` from your real git history |

Then run `build.py` and `render.mjs` again.

## What the numbers mean

- **Scope.** Claude Code on this computer only, for the dates shown on the last screen.
- **The full year.** Claude Code deletes detailed transcripts after 30 days by default (the `cleanupPeriodDays` setting) but keeps the list of prompts you typed, with times. So prompts, catchphrases, active days and streaks are exact for the whole year. Tokens for sessions whose transcript is gone are estimated from how long you worked in them, using the tokens-per-hour of the sessions that survive; cost, replies and lines are scaled to match. Estimates are rounded, marked on the cards, and `build.py` prints the likely range. Want only what the transcripts prove? Put `"full_year": false` in the config. Want next year to be exact? Set `"cleanupPeriodDays": 400` in `~/.claude/settings.json`.
- **The dollar figure** is what the same tokens would cost at Anthropic's API list prices (`pricing.json`, a snapshot you can edit). It is not what you paid.
- **Tokens** include cache reads, which is most of them for everyone.
- **Commits** are `git commit` commands Claude ran. **Lines written** are lines in files Claude wrote or edited.
- **Persona** is whichever of nine rules you score highest on (shipper, night shift, automator, novelist, delegator, marathoner, weekend warrior, diplomat, builder).

## Privacy

`collect.py` reads your local transcripts and prompt history and writes `out/stats.json`. That file includes your most-used phrases, so `out/` is git-ignored: keep it that way. The page loads three.js from the jsDelivr CDN and nothing else touches the network. Only what you see on the cards is in the page.

## How it works

- `scripts/collect.py`: counts tokens, models, hours, tools and phrases from `~/.claude/projects/**/*.jsonl`. Standard library only.
- `scripts/build.py`: prices the tokens, picks a persona, and fills `template/wrapped.html` to make one self-contained page.
- `template/wrapped.html`: three.js with a custom holographic foil shader. One timeline drives the interactive mode, the play-through and the frame-by-frame render.
- `scripts/render.mjs`: drives headless Chrome one frame at a time at double size and pipes the frames to ffmpeg.
- `assets/soundtrack.m4a`: synthesised from scratch with numpy (`tools/soundtrack.py`), no samples.

## Working on the repo itself

`python3 scripts/build.py --sample` builds the page from the made-up numbers in `examples/`, so you can change the design without touching your own data. If you are an AI assistant making someone's Wrapped, skip this and use their data.

## Credits

Made by [Aneeka Ishaq](https://github.com/aneeka-code) with Claude. MIT licence. If you post yours, leave the "make yours" line on so the next person can find it.

Unofficial fan project. Not affiliated with or endorsed by Anthropic or Spotify.
