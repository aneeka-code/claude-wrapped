#!/usr/bin/env python3
"""Claude Wrapped: collect usage stats from the Claude Code transcripts on this machine.
Reads ~/.claude/projects/**/*.jsonl (the detailed transcripts) and ~/.claude/history.jsonl (the list of
prompts you typed, which Claude Code keeps for much longer) and writes out/stats.json. Nothing leaves the machine.
Usage: python3 scripts/collect.py [year]     (default: the current year)"""
import json, glob, os, re, sys, collections, datetime as dt
YEAR = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get('WRAPPED_YEAR', dt.date.today().year))
CFG = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude'); root = os.path.join(CFG, 'projects')
OUT = os.path.abspath(os.environ.get('WRAPPED_OUT') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')); os.makedirs(OUT, exist_ok=True)
if not os.path.isdir(root): sys.exit(f'No Claude Code transcripts found at {root}. Is Claude Code installed on this machine?')
seen = set()
by_model = collections.defaultdict(lambda: collections.Counter())
by_day = collections.Counter(); by_hour = collections.Counter(); by_month = collections.Counter(); by_dow = collections.Counter()
tools = collections.Counter(); sessions = {}; projects = collections.Counter()
user_msgs = []; stamps = collections.defaultdict(list); lines_written = 0; files_touched = set(); commits = 0; agents = 0
replies = 0; all_sids = set(); sid_tok = collections.Counter()
def local(ts):
    try: return dt.datetime.fromisoformat(ts.replace('Z', '+00:00')).astimezone()
    except Exception: return None
for f in glob.glob(root + '/**/*.jsonl', recursive=True):
    proj = os.path.relpath(f, root).split(os.sep)[0]; all_sids.add(os.path.basename(f)[:-6])
    try: fh = open(f, errors='ignore')
    except Exception: continue
    for line in fh:
        try: d = json.loads(line)
        except Exception: continue
        if d.get('sessionId'): all_sids.add(d['sessionId'])
        ts = d.get('timestamp'); t = local(ts) if ts else None
        if not t or t.year != YEAR: continue
        sid = d.get('sessionId')
        if sid: stamps[sid].append(t)
        if sid:
            s = sessions.setdefault(sid, [t, t]); s[0] = min(s[0], t); s[1] = max(s[1], t)
        typ = d.get('type'); m = d.get('message') or {}
        if typ == 'assistant':
            key = (m.get('id'), d.get('requestId'))
            if key in seen: continue
            seen.add(key)
            u = m.get('usage') or {}; model = m.get('model') or 'unknown'
            if model.startswith('<'): continue
            cc = u.get('cache_creation') or {}
            c5 = cc.get('ephemeral_5m_input_tokens', 0) or 0; c1 = cc.get('ephemeral_1h_input_tokens', 0) or 0
            cw = u.get('cache_creation_input_tokens', 0) or 0
            if c5 + c1 == 0: c5 = cw
            row = dict(input=u.get('input_tokens', 0) or 0, output=u.get('output_tokens', 0) or 0, cache_read=u.get('cache_read_input_tokens', 0) or 0, cache_w5=c5, cache_w1=c1)
            tot = sum(row.values())
            if tot == 0: continue
            by_model[model].update(row); replies += 1; sid_tok[sid] += tot
            by_day[t.date().isoformat()] += tot; by_hour[t.hour] += 1; by_month[t.month] += tot; by_dow[t.weekday()] += 1
            projects[proj] += tot
            for b in m.get('content') or []:
                if isinstance(b, dict) and b.get('type') == 'tool_use':
                    n = b.get('name', '?'); tools[n] += 1; inp = b.get('input') or {}
                    if n in ('Write', 'Edit', 'MultiEdit', 'NotebookEdit'):
                        txt = inp.get('content') or inp.get('new_string') or ''
                        lines_written += txt.count('\n') + (1 if txt else 0)
                        if inp.get('file_path'): files_touched.add(inp['file_path'])
                    if n == 'Bash' and 'git commit' in (inp.get('command') or ''): commits += 1
                    if n in ('Agent', 'Task'): agents += 1
        elif typ == 'user' and not d.get('isMeta') and not d.get('isSidechain'):
            c = m.get('content'); txt = None
            if isinstance(c, str): txt = c
            elif isinstance(c, list) and all(isinstance(b, dict) and b.get('type') == 'text' for b in c): txt = ' '.join(b.get('text', '') for b in c)
            if txt and not txt.lstrip().startswith(('<', '[', 'This session is being continued', 'Caveat:')):
                txt = re.sub(r'<[^>]+>[\s\S]*?</[^>]+>', ' ', txt)
                if 0 < len(txt) < 1500: user_msgs.append((t, txt))
out = {'year': YEAR}
tot = collections.Counter()
for r in by_model.values(): tot.update(r)
if not sum(tot.values()): sys.exit(f'No Claude Code usage found for {YEAR} in {root}. Try another year: python3 scripts/collect.py {YEAR - 1}')
out['tokens'] = dict(tot); out['tokens_total'] = sum(tot.values())
out['models'] = {k: dict(v) for k, v in sorted(by_model.items(), key=lambda kv: -sum(kv[1].values()))}
out['replies'] = replies; out['sessions'] = len(sessions); out['prompts'] = len(user_msgs)
act = 0; longest = 0
for v in stamps.values():
    v.sort(); run = 0
    for a, b in zip(v, v[1:]):
        g = (b - a).total_seconds()
        if g < 900: act += g; run += g
        else: longest = max(longest, run); run = 0
    longest = max(longest, run)
out['hours'] = round(act / 3600, 1); out['longest_sitting_h'] = round(longest / 3600, 1)
# prompts repeated many times are automation, not typing: count them separately
heads = collections.Counter(t.strip()[:40] for _, t in user_msgs if len(t) >= 200)
isauto = lambda t: len(t) >= 200 and heads[t.strip()[:40]] >= 5
auto = sum(1 for _, t in user_msgs if isauto(t))
user_msgs = [(a, t) for a, t in user_msgs if not isauto(t)]
out['automated_runs'] = auto; out['prompts'] = len(user_msgs)
out['active_days'] = len(by_day); days = sorted(by_day)
out['first_day'] = days[0] if days else None; out['last_day'] = days[-1] if days else None
def streak(days):
    best = cur = 0; prev = None
    for x in days:
        d0 = dt.date.fromisoformat(x); cur = cur + 1 if prev and (d0 - prev).days == 1 else 1; best = max(best, cur); prev = d0
    return best
out['longest_streak'] = streak(days)
out['busiest_day'] = max(by_day.items(), key=lambda kv: kv[1]) if by_day else None
out['by_hour'] = [by_hour.get(h, 0) for h in range(24)]; out['by_month'] = [by_month.get(mo, 0) for mo in range(1, 13)]; out['by_dow'] = [by_dow.get(i, 0) for i in range(7)]
out['night_owl_replies'] = sum(by_hour.get(h, 0) for h in (0, 1, 2, 3, 4))
out['weekend_share'] = round((by_dow.get(5, 0) + by_dow.get(6, 0)) / max(1, replies), 3)
out['tools'] = dict((k, v) for k, v in tools.most_common() if not k.startswith('mcp__')); out['mcp_calls'] = sum(v for k, v in tools.items() if k.startswith('mcp__')); out['tool_calls'] = sum(tools.values())
out['lines_written'] = lines_written; out['files_touched'] = len(files_touched); out['commits'] = commits; out['agents'] = agents
out['projects'] = len(projects)
out['top_project_share'] = round(max(projects.values()) / max(1, sum(projects.values())), 3) if projects else 0
# words and phrases typed by the user
STOP = set('the a an to of and in is it i you for on that this with be can we do me my so are not as at have or if just but what was from all your will they them then there its it\'s im i\'m dont don\'t'.split())
SAID = {'please': r'\bplease\b|\bpls\b', 'thanks': r'\bthanks?\b|\bthank you\b|\bthx\b', 'sorry': r'\bsorry\b', 'fix': r'\bfix\b', 'why': r'\bwhy\b', 'cool': r'\bcool(er)?\b', 'again': r'\bagain\b', 'question_marks': r'\?', 'exclaims': r'!'}
def text_stats(msgs):
    words = collections.Counter(); grams = collections.Counter(); openers = collections.Counter()
    for _, txt in msgs:
        w = re.findall(r"[a-z']+", txt.lower())
        words.update(x for x in w if x not in STOP and len(x) > 2)
        for n in (2, 3, 4):
            for i in range(len(w) - n + 1):
                g = w[i:i + n]
                if sum(x in STOP for x in g) <= n - 2 or n == 2 and not all(x in STOP for x in g): grams[' '.join(g)] += 1
        if w: openers[' '.join(w[:2])] += 1
    low = ' \n '.join(t.lower() for _, t in msgs)
    return {'said': {k: len(re.findall(p, low)) for k, p in SAID.items()},
        'top_words': words.most_common(60), 'top_phrases': [(g, c) for g, c in grams.most_common(400) if c >= 4][:160], 'top_openers': openers.most_common(25),
        'avg_prompt_words': round(sum(len(t.split()) for _, t in msgs) / max(1, len(msgs)), 1),
        'shortest_prompts': collections.Counter(t.strip().lower() for _, t in msgs if len(t.strip()) <= 14).most_common(25)}
out.update(text_stats(user_msgs))
# The whole year. Claude Code deletes old transcripts (cleanupPeriodDays, 30 days by default) but keeps the list of
# prompts you typed, with times. So words, days and streaks for the full year are exact. For tokens, build.py works out
# tokens per working hour from the sessions that still have a transcript and applies it to the hours of those that do not.
# Working hours: the gap after each prompt, capped at an hour. Of the measures tried (prompts, characters typed, days,
# shorter caps) this predicted known sessions best.
H = []
try:
    for line in open(os.path.join(CFG, 'history.jsonl'), errors='ignore'):
        try: d = json.loads(line); t = dt.datetime.fromtimestamp(int(d['timestamp']) / 1000).astimezone()
        except Exception: continue
        txt = re.sub(r'\[(Pasted text|Image)[^\]]*\]', ' ', d.get('display') or '').strip()
        if t.year != YEAR or not txt or txt.startswith('/') or len(txt) >= 1500: continue
        H.append((t, txt, d.get('sessionId')))
except OSError: pass
if H:
    tdays = set(by_day); has = lambda t, sid: (sid in all_sids) if sid else (t.date().isoformat() in tdays)
    gone = collections.Counter(t.month for t, _, sid in H if not has(t, sid))
    alld = sorted(tdays | {t.date().isoformat() for t, _, _ in H})
    full = text_stats([(t, x) for t, x, _ in H])
    by_s = collections.defaultdict(list)
    for t, _, sid in H: by_s[sid or 'day:' + t.date().isoformat()].append(t)
    est = []   # one row per session: working hours by month, and its real token count if the transcript survives (None if gone)
    for sid, ts in by_s.items():
        ts.sort(); hrs = collections.Counter()
        for a, b in zip(ts, ts[1:] + [None]): hrs[a.month] += min((b - a).total_seconds(), 3600) / 3600 if b else 1
        kept = has(ts[0], None if sid.startswith('day:') else sid)
        if kept and not sid_tok.get(sid): continue   # counted already, but cannot be tied to one session
        est.append({'hours': {str(m): round(h, 3) for m, h in hrs.items()}, 'tokens': sid_tok[sid] if kept else None})
    full.update(prompts=len(H), prompts_with_transcript=len(H) - sum(gone.values()), prompts_gone_by_month=[gone.get(mo, 0) for mo in range(1, 13)], sessions_for_estimate=est,
        first_day=alld[0], last_day=alld[-1], active_days=len(alld), longest_streak=streak(alld), sessions=len(set(sessions) | {sid for _, _, sid in H if sid}))
    out['full'] = full
json.dump(out, open(os.path.join(OUT, 'stats.json'), 'w'), indent=1, default=str)
print(f"wrote stats.json: {out['tokens_total']:,} tokens, {len(out['models'])} models, {out['sessions']} sessions, {out['first_day']} to {out['last_day']}")
if out.get('full'): print(f"prompt history: {out['full']['prompts']:,} prompts, {out['full']['first_day']} to {out['full']['last_day']}; {out['full']['prompts_with_transcript']:,} of them still have a transcript")
