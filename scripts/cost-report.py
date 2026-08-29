"""cost-report.py - receipts for the architect loop.

Walks the local Claude Code transcripts under ~/.claude/projects, adds up
the token usage recorded on assistant messages, and prints an estimated
cost breakdown by role (architect / builder / verifier / other), model,
or session. The point is to show, with real numbers from your own
machine, what the dispatch-don't-do loop saved you versus running
everything at architect rates.

Usage:
    python scripts/cost-report.py
    python scripts/cost-report.py --days 7
    python scripts/cost-report.py --by model
    python scripts/cost-report.py --by session --project my-repo
    python scripts/cost-report.py --json
    python scripts/cost-report.py --prices my-prices.json

Options:
    --projects-dir PATH   transcripts root (default ~/.claude/projects)
    --project SLUG        only project dirs whose name contains SLUG
    --days N              only records from the last N days (default 30)
    --by role|model|session   grouping for the table (default role)
    --prices FILE         JSON {"model-substring": {"input": x, "output": y}}
                          per MTok, overriding the built-in defaults
    --json                emit the same data as JSON instead of a table

Honest caveat: these numbers are estimates derived from local transcript
files, not billing data. They use list prices, ignore batch discounts,
server-side tools, and anything not written to a transcript on this
machine. Models whose id matches no price entry are priced at opus rates
so the estimate errs high rather than low.
"""

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_PRICES = {
    "opus": {"input": 5.0, "output": 25.0},
    "fable": {"input": 5.0, "output": 25.0},
    "sonnet": {"input": 3.0, "output": 15.0},
    "haiku": {"input": 1.0, "output": 5.0},
}

CACHE_READ_FACTOR = 0.10
CACHE_CREATE_FACTOR = 1.25


def role_for_model(model):
    m = (model or "").lower()
    if "opus" in m or "fable" in m:
        return "architect"
    if "sonnet" in m:
        return "builder"
    if "haiku" in m:
        return "verifier"
    return "other"


def prices_for_model(model, prices):
    m = (model or "").lower()
    best = None
    for sub, p in prices.items():
        if sub.lower() in m:
            if best is None or len(sub) > len(best[0]):
                best = (sub, p)
    if best:
        return best[1]
    # No match: price at architect (opus) rates so the estimate errs high.
    return prices.get("opus", {"input": 5.0, "output": 25.0})


def cost_usd(inp, out, cread, ccreate, rates):
    pi = float(rates.get("input", 5.0))
    po = float(rates.get("output", 25.0))
    return (
        inp * pi
        + out * po
        + cread * pi * CACHE_READ_FACTOR
        + ccreate * pi * CACHE_CREATE_FACTOR
    ) / 1_000_000.0


def parse_ts(value):
    if not isinstance(value, str):
        return None
    try:
        v = value.strip()
        if v.endswith("Z"):
            v = v[:-1] + "+00:00"
        dt = datetime.fromisoformat(v)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        return None


def usage_key(u):
    return (
        u.get("input_tokens"),
        u.get("output_tokens"),
        u.get("cache_creation_input_tokens"),
        u.get("cache_read_input_tokens"),
    )


def iter_usage_records(jsonl_path, cutoff, notes):
    """Yield deduped usage records from one transcript file."""
    seen = set()
    try:
        fh = jsonl_path.open("r", encoding="utf-8", errors="replace")
    except OSError:
        return
    with fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except (json.JSONDecodeError, ValueError):
                continue
            if not isinstance(rec, dict) or rec.get("type") != "assistant":
                continue
            msg = rec.get("message")
            if not isinstance(msg, dict):
                continue
            usage = msg.get("usage")
            if not isinstance(usage, dict):
                continue
            msg_id = msg.get("id")
            if msg_id:
                key = (msg_id, usage_key(usage))
                if key in seen:
                    continue
                seen.add(key)
            ts = parse_ts(rec.get("timestamp"))
            if cutoff is not None:
                if ts is None:
                    notes["no_timestamp"] += 1
                elif ts < cutoff:
                    continue
            yield {
                "model": msg.get("model") or "unknown",
                "session": rec.get("sessionId") or jsonl_path.stem,
                "sidechain": bool(rec.get("isSidechain")),
                "input": int(usage.get("input_tokens") or 0),
                "output": int(usage.get("output_tokens") or 0),
                "cache_read": int(usage.get("cache_read_input_tokens") or 0),
                "cache_create": int(usage.get("cache_creation_input_tokens") or 0),
            }


def collect(projects_dir, project_slug, cutoff, notes):
    records = []
    dirs = [d for d in sorted(projects_dir.iterdir()) if d.is_dir()]
    if project_slug:
        want = project_slug.lower()
        dirs = [d for d in dirs if want in d.name.lower()]
    for d in dirs:
        for f in sorted(d.rglob("*.jsonl")):
            records.extend(iter_usage_records(f, cutoff, notes))
    return records


def aggregate(records, by, prices):
    groups = {}
    for r in records:
        if by == "role":
            key = role_for_model(r["model"])
        elif by == "model":
            key = r["model"]
        else:
            key = r["session"]
        g = groups.setdefault(
            key,
            {
                "models": set(),
                "input": 0,
                "output": 0,
                "cache_read": 0,
                "cache_create": 0,
                "cost": 0.0,
            },
        )
        g["models"].add(r["model"])
        g["input"] += r["input"]
        g["output"] += r["output"]
        g["cache_read"] += r["cache_read"]
        g["cache_create"] += r["cache_create"]
        g["cost"] += cost_usd(
            r["input"],
            r["output"],
            r["cache_read"],
            r["cache_create"],
            prices_for_model(r["model"], prices),
        )
    return groups


ROLE_ORDER = {"architect": 0, "builder": 1, "verifier": 2, "other": 3}


def sorted_group_names(groups, by):
    if by == "role":
        return sorted(groups, key=lambda k: ROLE_ORDER.get(k, 9))
    return sorted(groups, key=lambda k: -groups[k]["cost"])


def build_report(records, by, prices, notes):
    groups = aggregate(records, by, prices)
    architect_rates = prices.get("opus", {"input": 5.0, "output": 25.0})
    totals = {"input": 0, "output": 0, "cache_read": 0, "cache_create": 0, "cost": 0.0}
    rows = []
    for name in sorted_group_names(groups, by):
        g = groups[name]
        rows.append(
            {
                by: name,
                "models": sorted(g["models"]),
                "input_tokens": g["input"],
                "output_tokens": g["output"],
                "cache_read_tokens": g["cache_read"],
                "cache_creation_tokens": g["cache_create"],
                "estimated_cost_usd": round(g["cost"], 2),
            }
        )
        for k in ("input", "output", "cache_read", "cache_create"):
            totals[k] += g[k]
        totals["cost"] += g["cost"]
    all_at_architect = cost_usd(
        totals["input"],
        totals["output"],
        totals["cache_read"],
        totals["cache_create"],
        architect_rates,
    )
    diff = all_at_architect - totals["cost"]
    pct = (diff / all_at_architect * 100.0) if all_at_architect > 0 else 0.0

    lead = {"tokens": 0}
    dispatched = {"tokens": 0}
    for r in records:
        tgt = dispatched if r["sidechain"] else lead
        tgt["tokens"] += r["input"] + r["output"] + r["cache_read"] + r["cache_create"]

    return {
        "grouped_by": by,
        "rows": rows,
        "totals": {
            "input_tokens": totals["input"],
            "output_tokens": totals["output"],
            "cache_read_tokens": totals["cache_read"],
            "cache_creation_tokens": totals["cache_create"],
            "estimated_cost_usd": round(totals["cost"], 2),
        },
        "receipt": {
            "all_at_architect_rates_usd": round(all_at_architect, 2),
            "actual_estimate_usd": round(totals["cost"], 2),
            "difference_usd": round(diff, 2),
            "difference_percent": round(pct, 1),
        },
        "sidechain_split": {
            "dispatched_tokens": dispatched["tokens"],
            "lead_tokens": lead["tokens"],
        },
        "records_without_timestamp_included": notes["no_timestamp"],
        "caveat": (
            "Estimates derived from local transcripts at list prices, "
            "not billing data; treat as directional, not gospel."
        ),
    }


def fmt_table(report, by):
    header = [
        by,
        "models seen",
        "input tok",
        "output tok",
        "cache-read tok",
        "est cost USD",
    ]
    lines_data = []
    for row in report["rows"]:
        models = ", ".join(row["models"])
        if len(models) > 40:
            models = models[:37] + "..."
        lines_data.append(
            [
                str(row[by]),
                models,
                "{:,}".format(row["input_tokens"]),
                "{:,}".format(row["output_tokens"]),
                "{:,}".format(row["cache_read_tokens"]),
                "{:,.2f}".format(row["estimated_cost_usd"]),
            ]
        )
    t = report["totals"]
    lines_data.append(
        [
            "TOTAL",
            "",
            "{:,}".format(t["input_tokens"]),
            "{:,}".format(t["output_tokens"]),
            "{:,}".format(t["cache_read_tokens"]),
            "{:,.2f}".format(t["estimated_cost_usd"]),
        ]
    )
    widths = [len(h) for h in header]
    for row in lines_data:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    def fmt_row(cells):
        parts = []
        for i, cell in enumerate(cells):
            if i < 2:
                parts.append(cell.ljust(widths[i]))
            else:
                parts.append(cell.rjust(widths[i]))
        return "  ".join(parts).rstrip()

    out = [fmt_row(header), fmt_row(["-" * w for w in widths])]
    for row in lines_data[:-1]:
        out.append(fmt_row(row))
    out.append(fmt_row(["-" * w for w in widths]))
    out.append(fmt_row(lines_data[-1]))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Estimate spend from local Claude Code transcripts."
    )
    ap.add_argument(
        "--projects-dir",
        default=None,
        help="transcripts root (default: ~/.claude/projects)",
    )
    ap.add_argument("--project", default=None, help="filter project dirs by slug")
    ap.add_argument("--days", type=int, default=30, help="look-back window (default 30)")
    ap.add_argument(
        "--by",
        choices=["role", "model", "session"],
        default="role",
        help="grouping (default role)",
    )
    ap.add_argument("--prices", default=None, help="JSON price overrides per MTok")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    args = ap.parse_args(argv)

    if args.projects_dir:
        projects_dir = Path(args.projects_dir).expanduser()
    else:
        projects_dir = Path("~/.claude/projects").expanduser()
    if not projects_dir.is_dir():
        print("No transcripts found: {} does not exist.".format(projects_dir))
        return 1

    prices = dict(DEFAULT_PRICES)
    if args.prices:
        pf = Path(args.prices).expanduser()
        try:
            overrides = json.loads(pf.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print("Could not read prices file {}: {}".format(pf, e))
            return 1
        if not isinstance(overrides, dict):
            print("Prices file must be a JSON object of model-substring entries.")
            return 1
        prices.update(overrides)

    cutoff = None
    if args.days and args.days > 0:
        cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)

    notes = defaultdict(int)
    records = collect(projects_dir, args.project, cutoff, notes)
    if not records:
        print(
            "No usage records matched (dir={}, project={}, last {} days).".format(
                projects_dir, args.project or "any", args.days
            )
        )
        return 0

    report = build_report(records, args.by, prices, notes)

    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    print(fmt_table(report, args.by))
    r = report["receipt"]
    print()
    print(
        "If every token above had run at architect rates: ${:,.2f}. "
        "Actual estimate: ${:,.2f}. Difference: ${:,.2f} ({:.1f} percent).".format(
            r["all_at_architect_rates_usd"],
            r["actual_estimate_usd"],
            r["difference_usd"],
            r["difference_percent"],
        )
    )
    s = report["sidechain_split"]
    total_split = s["dispatched_tokens"] + s["lead_tokens"]
    if total_split:
        print(
            "Dispatched (sidechain) vs lead tokens: {:,} vs {:,} "
            "({:.1f} percent dispatched).".format(
                s["dispatched_tokens"],
                s["lead_tokens"],
                s["dispatched_tokens"] / total_split * 100.0,
            )
        )
    if report["records_without_timestamp_included"]:
        print(
            "Note: {} records had no parseable timestamp and were included "
            "anyway.".format(report["records_without_timestamp_included"])
        )
    print(
        "Caveat: these are estimates derived from local transcripts, "
        "not billing data."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
