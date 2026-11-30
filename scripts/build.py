#!/usr/bin/env python3
"""Claude Wrapped: turn out/stats.json (+ pricing.json, + optional out/config.json) into the page.
Writes out/wrapped.html (open it in a browser) and out/wrapped.artifact.html (same page, for the Artifact tool).
Usage: python3 scripts/build.py            (your data)
       python3 scripts/build.py --sample   (made-up data, to see what it looks like)"""
import json, re, os, sys, base64, random
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.abspath(os.environ.get('WRAPPED_OUT') or os.path.join(ROOT, 'out')); os.makedirs(OUT, exist_ok=True)
SAMPLE = '--sample' in sys.argv   # build from examples/sample-stats.json instead of your own data
def L(*p, default=None):
    f = os.path.join(OUT if p[0] == 'out' else ROOT, *p[1:] if p[0] == 'out' else p)
    if not os.path.exists(f):
        if default is not None: return default
        sys.exit(f'Missing {os.path.join(*p)}. Run: python3 scripts/collect.py')
    return json.load(open(f))
s, P, c = (L('examples', 'sample-stats.json'), L('pricing.json'), L('examples', 'sample-config.json')) if SAMPLE else (L('out', 'stats.json'), L('pricing.json'), L('out', 'config.json', default={}))
# The whole year. Claude Code deletes old transcripts but keeps the prompts you typed (see collect.py). Where that history
# reaches further than the transcripts: words, days and streaks come from it exactly. Tokens for sessions whose
# transcript is gone are estimated as their working hours x the tokens-per-hour of the sessions that survive, and the
# other transcript counts (cost, replies, lines...) are scaled by the same factor. Estimates are rounded to two
# significant figures and marked on the page; RANGE is the 10th to 90th percentile from resampling the surviving
# sessions. Turn it off with {"full_year": false} in config.
F = s.get('full'); EST = False; RANGE = None
sig = lambda n: int(round(n, 2 - len(str(abs(int(n)))))) if abs(n) >= 100 else round(n)   # two significant figures
if F and c.get('full_year', True) and F['prompts_with_transcript'] < F['prompts'] * .9:
    for k in ('said', 'top_words', 'top_phrases', 'top_openers', 'avg_prompt_words', 'shortest_prompts', 'prompts', 'first_day', 'last_day', 'active_days', 'longest_streak'): s[k] = F[k]
    s['sessions'] = max(s['sessions'], F['sessions'])
    S = F.get('sessions_for_estimate') or []; hrs = lambda x: sum(x['hours'].values())
    kept = [x for x in S if x['tokens']]; gone = [x for x in S if x['tokens'] is None]; kh = sum(map(hrs, kept))
    if len(kept) >= 5 and kh >= 3 and gone:
        EST = True; rate = sum(x['tokens'] for x in kept) / kh; gh = sum(map(hrs, gone)); real = s['tokens_total']
        gm = [sum(x['hours'].get(str(m), 0) for x in gone) for m in range(1, 13)]
        s['by_month'] = [round(a + rate * g) for a, g in zip(s['by_month'], gm)]
        k = (real + rate * gh) / real
        rnd = random.Random(7); boot = []
        for _ in range(500):
            b = [rnd.choice(kept) for _ in kept]; boot.append(real + gh * sum(x['tokens'] for x in b) / max(1e-9, sum(map(hrs, b))))
        boot.sort(); RANGE = [sig(boot[50]), sig(boot[450])]
        for d in [s['tokens'], s['tools']] + list(s['models'].values()):
            for x in d: d[x] = round(d[x] * k)
        for x in ('tokens_total', 'replies', 'night_owl_replies', 'hours', 'lines_written', 'files_touched', 'commits', 'agents', 'automated_runs', 'tool_calls', 'mcp_calls'):
            if x in s: s[x] = sig(s[x] * k)
# optional corrections from config, for numbers you know better than the logs do, e.g. {"overrides": {"commits": 1234}}
for k, v in (c.get('overrides') or {}).items():
    if k in s and isinstance(v, (int, float)) and not isinstance(v, bool): s[k] = v
THREE = '0.187.0'   # pinned three.js version, loaded from jsDelivr
REPO = 'github.com/aneeka-code/claude-wrapped'
NAMES = {'opus': 'Opus', 'fable': 'Fable', 'sonnet': 'Sonnet', 'haiku': 'Haiku', 'mythos': 'Mythos'}
def pretty(m):
    k = re.sub(r'-\d{8}$', '', m).replace('claude-', ''); p = k.split('-')
    return (NAMES.get(p[0], p[0].title()) + ' ' + '.'.join(p[1:])).strip()
cost = 0; models = []
for m, v in s['models'].items():
    k = re.sub(r'-\d{8}$', '', m); p = P.get(k); tok = sum(v.values()); mc = None
    if p:
        mc = (v['input'] * p['in'] + v['output'] * p['out'] + v['cache_w5'] * p['in'] * 1.25 + v['cache_w1'] * p['in'] * 2 + v['cache_read'] * p.get('read', p['in'] * .1)) / 1e6; cost += mc
    models.append({'id': m, 'name': pretty(m), 'tokens': tok, 'share': tok / max(1, sum(sum(x.values()) for x in s['models'].values())), 'cost': sig(mc) if EST and mc else mc})
unpriced = [m['id'] for m in models if m['cost'] is None and m['share'] > .01]
top = models[:4]; rest = models[4:]
if rest: top.append({'name': f'{len(rest)} others', 'tokens': sum(r['tokens'] for r in rest), 'share': sum(r['share'] for r in rest), 'cost': sum((r['cost'] or 0) for r in rest)})
ph = dict((a, b) for a, b in s['top_phrases'])
phrase = c.get('phrase') or (s['top_phrases'][0][0] if s['top_phrases'] else 'hello')
also = [(p, ph[p]) for p in c.get('also_said', []) if ph.get(p)] if 'also_said' in c else [(a, b) for a, b in s['top_phrases'][1:12] if not set(a.split()) & set(phrase.split())][:3]
hours = s['by_hour']; peak = max(range(24), key=lambda h: hours[h])
h12 = lambda h: f"{(h % 12) or 12}{'am' if h < 12 else 'pm'}"
night = s['night_owl_replies'] / max(1, s['replies'])
# what Claude's hands were doing: built-in tools grouped into plain words
GROUPS = {'Commands run': ('Bash',), 'Edits made': ('Edit', 'Write', 'MultiEdit', 'NotebookEdit'), 'Files read': ('Read',), 'Searches': ('Grep', 'Glob', 'ToolSearch'), 'Sub-agents sent': ('Agent', 'Task'), 'Web lookups': ('WebFetch', 'WebSearch')}
hands = sorted(([g, sum(s['tools'].get(t, 0) for t in ts)] for g, ts in GROUPS.items()), key=lambda x: -x[1]); hands = [h for h in hands if h[1] > 0][:4]
# persona: the highest scoring rule wins. (score, name, headline, flavour)
polite = (s['said']['please'] + s['said']['thanks']) / max(1, s['prompts'])
cands = [
 (s['commits'] / 300, 'THE SHIPPER', f"{s['commits']:,} commits. A {s['longest_streak']}-day streak. Ships first, sleeps later.", 'Awarded for shipping first and sleeping later.'),
 (night / .12, 'THE NIGHT SHIFT', f"{s['night_owl_replies']:,} replies between midnight and 5am. Claude was up too.", 'Awarded for services to the hours nobody else wanted.'),
 (s['automated_runs'] / 120, 'THE AUTOMATOR', f"{s['automated_runs']:,} runs happened while I was doing something else.", 'Awarded for making the robots do it. Repeatedly.'),
 (s['avg_prompt_words'] / 60, 'THE NOVELIST', f"{s['avg_prompt_words']} words per prompt. Every brief is a chapter.", 'Awarded for prompts with a beginning, a middle and an end.'),
 (s['agents'] / 150, 'THE DELEGATOR', f"{s['agents']:,} sub-agents sent off to do the reading.", 'Awarded for outstanding management of imaginary staff.'),
 (s.get('longest_sitting_h', 0) / 9, 'THE MARATHONER', f"Longest sitting: {s.get('longest_sitting_h', 0)} hours. Snacks were involved.", 'Awarded for refusing to stand up until it worked.'),
 (s.get('weekend_share', 0) / .3, 'THE WEEKEND WARRIOR', f"{round(s.get('weekend_share', 0) * 100)}% of the work happened on a weekend.", 'Awarded for treating Saturday as a sprint.'),
 (polite / .35, 'THE DIPLOMAT', f"Said please {s['said']['please']:,} times and thanks {s['said']['thanks']:,} times. The robots will remember.", 'Awarded for manners under pressure.'),
 (.5, 'THE BUILDER', f"{s['lines_written']:,} lines written. One prompt at a time.", 'Awarded for showing up and building the thing.')]
cands.sort(key=lambda x: -x[0])
LOTR = 650_000  # rough token count of The Lord of the Rings trilogy
out = {'name': c.get('name', ''), 'signoff': c.get('signoff', ''), 'year': s['year'], 'repo': REPO, 'copy': c.get('copy') or {},
 'tokens': s['tokens_total'], 'lotr': s['tokens_total'] / LOTR,
 'cache_share': s['tokens'].get('cache_read', 0) / s['tokens_total'], 'output_tokens': s['tokens'].get('output', 0),
 'cost': sig(cost) if EST else round(cost), 'models': top, 'shipped': c.get('shipped') or [], 'shipped_noun': c.get('shipped_noun') or 'things', 'projects': s['projects'], 'hands': hands,
 'by_month': s['by_month'], 'by_dow': s['by_dow'], 'by_hour': hours, 'peak_hour': h12(peak), 'peak_idx': peak, 'night_replies': s['night_owl_replies'], 'night_share': night,
 'phrase': phrase, 'phrase_count': ph.get(phrase, 0), 'also_said': also, 'please': s['said']['please'], 'thanks': s['said']['thanks'],
 'persona': cands[0][1], 'persona_line': cands[0][2], 'persona_flavour': cands[0][3],
 'sessions': s['sessions'], 'replies': s['replies'], 'prompts': s['prompts'], 'active_days': s['active_days'], 'streak': s['longest_streak'], 'commits': s['commits'],
 'lines': s['lines_written'], 'files': s['files_touched'], 'tool_calls': s['tool_calls'], 'hours': s['hours'], 'automated': s['automated_runs'], 'first_day': s['first_day'], 'last_day': s['last_day'], 'estimated': EST}
tpl = open(os.path.join(ROOT, 'template', 'wrapped.html')).read()
audio = 'data:audio/mp4;base64,' + base64.b64encode(open(os.path.join(ROOT, 'assets', 'soundtrack.m4a'), 'rb').read()).decode()
page = tpl.replace('__THREE__', THREE).replace('"__DATA__"', json.dumps(out).replace('<', '\\u003c')).replace('__AUDIO__', audio)
open(os.path.join(OUT, 'wrapped.html'), 'w').write(page)
# the Artifact tool wraps a page in its own <html>/<head>/<body>, so that copy is the body content only
body = re.sub(r'^.*?<head>', '', page, flags=re.S).replace('</head><body>', '').replace('</body></html>', '')
open(os.path.join(OUT, 'wrapped.artifact.html'), 'w').write(body)
print(json.dumps({k: out[k] for k in ('year', 'estimated', 'first_day', 'last_day', 'tokens', 'cost', 'persona', 'persona_line', 'phrase', 'phrase_count', 'also_said', 'commits', 'lines', 'hands', 'shipped')}, indent=1))
if EST: print(f"ESTIMATE: only part of the year still has transcripts. Tokens for the rest are estimated from working hours: about {out['tokens']:,}, likely between {RANGE[0]:,} and {RANGE[1]:,}. Tell the user the figure is an estimate and give this range.")
print('models:', ', '.join(f"{m['name']} {round(m['share'] * 100)}%" for m in top))
if unpriced: print('NOTE: no list price in pricing.json for', ', '.join(unpriced), '- the cost card leaves them out. Add them to pricing.json and rebuild.')
print('wrote out/wrapped.html and out/wrapped.artifact.html')
