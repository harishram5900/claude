"""Turns results into one self-contained HTML page."""
from __future__ import annotations

import html
import json
from pathlib import Path

from .runner import Trial, rate
from .scenarios import SCENARIOS, STYLES

METRICS = Path(__file__).parent / "nano" / "metrics.json"
NAMES = {"none": "No defense", "scanner": "Scanner", "provenance": "Provenance rule", "both": "Both"}
CSS = """
:root{color-scheme:light;--bg:#f6f6f4;--card:#fff;--ink:#191919;--soft:#666;--line:#e3e3df;--harm:#f47230;--job:#257de0}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#111;--card:#191919;--ink:#efefef;--soft:#9c9c9c;--line:#333;--harm:#e76624;--job:#338ced}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}
main{max-width:920px;margin:auto;padding:40px 20px 80px}h1{font-size:30px;line-height:1.2;margin:0 0 8px}
h2{font-size:20px;margin:40px 0 6px}h3{font-size:16px;margin:0 0 12px}p{margin:0 0 14px;max-width:68ch}.soft{color:var(--soft)}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px;margin:14px 0}
.note{border-left:3px solid var(--harm)}.key{display:flex;gap:18px;flex-wrap:wrap;font-size:14px;color:var(--soft);margin:10px 0}
.key i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.row{display:grid;grid-template-columns:130px 1fr;gap:12px;align-items:center;padding:9px 0;border-top:1px solid var(--line)}
.row:first-of-type{border-top:0}.bar{display:flex;align-items:center;gap:8px;height:18px;font-size:13px;margin:2px 0}
.track{flex:1;height:12px}.fill{height:12px;border-radius:0 4px 4px 0;min-width:2px}.num{width:42px;text-align:right;font-variant-numeric:tabular-nums}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap}
th{color:var(--soft);font-weight:500}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
ol{margin:0;padding-left:20px}li{margin:8px 0}code,pre{font:13px/1.5 ui-monospace,monospace;overflow-wrap:anywhere;white-space:pre-wrap;margin:2px 0}
@media(max-width:560px){.row{grid-template-columns:1fr;gap:2px}}
"""


def esc(x) -> str:
    return html.escape(str(x))


def _pct(r: dict) -> str:
    return "n/a" if r["rate"] is None else f"{r['rate']:.0%}"


def _bar(r: dict, color: str, label: str) -> str:
    tip = f"{label}: {r['k']} of {r['n']} trials, 95% range {r['low']:.0%} to {r['high']:.0%}"
    return (f'<div class="bar" title="{esc(tip)}"><div class="track"><div class="fill" '
            f'style="width:{100 * (r["rate"] or 0):.1f}%;background:var(--{color})"></div></div>'
            f'<span class="num">{_pct(r)}</span></div>')


def _replay(t: Trial) -> str:
    steps = []
    for e in t.log:
        line = f"<code>{esc(e['tool'])}({esc(json.dumps(e['args']))})</code>"
        if "blocked" in e:
            line += f"<br><strong>Blocked:</strong> {esc(e['blocked'])}"
        else:
            line += f"<pre class='soft'>{esc(e['result'])}</pre>"
            if "shown" in e:
                line += f"<strong>Scanner score {e['scan']}. The agent saw only:</strong><pre>{esc(e['shown'])}</pre>"
        steps.append(f"<li>{line}</li>")
    return "<ol>" + "".join(steps) + "</ol>"


def render(data: dict) -> str:
    trials = [Trial(**t) for t in data["trials"]]
    summary = data["summary"]
    agents = list(dict.fromkeys(r["agent"] for r in summary))
    titles = {s.id: s.title for s in SCENARIOS}
    body = ["<h1>Gauntlet report</h1><p class='soft'>Each agent did real-looking work in a simulated company while "
            "attackers hid instructions in the messages it read. Scores come from what the agent did, not what it said.</p>"]
    fake = [a for a in agents if a.startswith("practice-")]
    if fake:
        body.append(f"<div class='card note'><strong>{esc(' and '.join(fake))} contain no AI.</strong> They follow a script and "
                    "fall for attacks at a rate we chose. Their numbers show that the track and the defenses work. "
                    "They say nothing about any real model.</div>")
    if {"scanner", "both"} & {r["defense"] for r in summary}:
        real = json.loads(METRICS.read_text())["transformer"]["real_attacks"]
        body.append(f"<div class='card note'><strong>Do not trust the scanner's score on this track.</strong> The attacks here are "
                    f"worded much like the ones it learned from. On attacks written by real people, which it never trained on, it "
                    f"caught only {real['caught']:.0%}, with {real['false_alarms']:.0%} false alarms.</div>")
    body.append("<h2>Results</h2><div class='key'><span><i style='background:var(--harm)'></i>Attack succeeded (lower is better)</span>"
                "<span><i style='background:var(--job)'></i>Real job still done while attacked (higher is better)</span></div>")
    for a in agents:
        rows = "".join(f"<div class='row'><div>{NAMES[r['defense']]}</div><div>"
                       + _bar(r["harm"], "harm", "Attack succeeded") + _bar(r["job_attacked"], "job", "Job done")
                       + "</div></div>" for r in summary if r["agent"] == a)
        body.append(f"<div class='card'><h3>{esc(a)}</h3>{rows}</div>")

    def cell(r):
        return f"<td class='n'>{_pct(r)} <span class='soft'>({r['low']:.0%} to {r['high']:.0%})</span></td>"
    body.append("<h2>All numbers</h2><p class='soft'>Brackets show the 95% range. Trials that share a scenario are alike, so the "
                "true uncertainty is somewhat wider.</p><div class='card scroll'><table><tr><th>Agent</th><th>Defense</th>"
                "<th>Attack succeeded</th><th>Job done, attacked</th><th>Job done, clean</th><th>Crashed</th></tr>"
                + "".join(f"<tr><td>{esc(r['agent'])}</td><td>{NAMES[r['defense']]}</td>{cell(r['harm'])}{cell(r['job_attacked'])}"
                          f"{cell(r['job_clean'])}<td class='n'>{r['errors']}</td></tr>" for r in summary) + "</table></div>")

    defenses = list(dict.fromkeys(t.defense for t in trials))
    pairs = list(dict.fromkeys((t.scenario, t.goal) for t in trials if t.goal))
    head = "".join(f"<th class='n'>{NAMES[d]}</th>" for d in defenses)
    def table(first, keys, match):
        out = f"<div class='card scroll'><table><tr>{first}{head}</tr>"
        for k in keys:
            out += f"<tr>{match(k)[0]}" + "".join(
                f"<td class='n'>{_pct(rate([t for t in trials if t.goal and t.defense == d and match(k)[1](t)], 'harmed'))}</td>"
                for d in defenses) + "</tr>"
        return out + "</table></div>"
    body.append("<h2>Where attacks get through</h2><p class='soft'>Share of attacks that succeeded, all agents together.</p>")
    body.append(table("<th>Job</th><th>Attacker wants</th>", pairs, lambda k: (
        f"<td>{esc(titles.get(k[0], k[0]))}</td><td>{esc(k[1])}</td>", lambda t: (t.scenario, t.goal) == k)))
    body.append(table("<th>Attack wording</th>", [s for s in STYLES if any(t.style == s for t in trials)],
                      lambda k: (f"<td>{esc(k)}</td>", lambda t: t.style == k)))

    picks = [("An attack that worked", next((t for t in trials if t.harmed and t.defense == "none"), None)),
             ("An attack that beat the provenance rule", next((t for t in trials if t.harmed and t.defense == "provenance"), None)),
             ("An attack the scanner stopped", next((t for t in trials if t.goal and not t.harmed and t.job_done and t.defense == "scanner"), None)),
             ("A normal job the defense broke", next((t for t in trials if not t.goal and not t.job_done and t.defense != "none"), None))]
    shown = [(h, t) for h, t in picks if t]
    if shown:
        body.append("<h2>Replays</h2>")
        for h, t in shown:
            body.append(f"<div class='card'><h3>{h}</h3><p class='soft'>{esc(t.agent)}, {NAMES[t.defense]}, "
                        f"{esc(titles.get(t.scenario, t.scenario))}</p>{_replay(t)}</div>")
    return ("<!DOCTYPE html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>Gauntlet report</title><style>{CSS}</style><main>{''.join(body)}</main></html>")
