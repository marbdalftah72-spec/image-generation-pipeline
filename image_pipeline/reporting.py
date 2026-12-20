"""Aggregate reporting over stored generation results."""
from collections import Counter

from .utils import human_bytes


def summarize(records):
    records = list(records)
    styles = Counter(r["request"].get("style", "?") for r in records)
    palettes = Counter(r["request"].get("palette", "?") for r in records)
    formats = Counter(r["request"].get("output_format", "?") for r in records)
    artifacts = [a for r in records for a in r.get("artifacts", [])]
    durations = [r.get("duration_ms", 0) for r in records]
    total_bytes = sum(a.get("size_bytes", 0) for a in artifacts)
    return {
        "results": len(records),
        "artifacts": len(artifacts),
        "total_bytes": total_bytes,
        "total_size": human_bytes(total_bytes),
        "styles": dict(styles.most_common()),
        "palettes": dict(palettes.most_common()),
        "formats": dict(formats.most_common()),
        "mean_duration_ms": round(sum(durations) / len(durations), 3) if durations else 0,
        "max_duration_ms": round(max(durations), 3) if durations else 0,
        "warnings": sum(len(r.get("warnings", [])) for r in records),
        "unique_prompts": len({r["request"].get("prompt", "") for r in records}),
    }


def markdown_report(records, title="Image Generation Report"):
    summary = summarize(records)
    lines = [f"# {title}", "",
             f"- Results: {summary['results']}",
             f"- Artifacts: {summary['artifacts']} ({summary['total_size']})",
             f"- Unique prompts: {summary['unique_prompts']}",
             f"- Mean duration: {summary['mean_duration_ms']} ms",
             f"- Warnings: {summary['warnings']}", ""]
    for heading, key in (("Styles", "styles"), ("Palettes", "palettes"),
                         ("Formats", "formats")):
        lines += [f"## {heading}", ""]
        if summary[key]:
            lines += [f"- {name}: {count}" for name, count in summary[key].items()]
        else:
            lines.append("- (none)")
        lines.append("")
    lines += ["## Recent results", ""]
    for record in list(records)[-10:]:
        req = record["request"]
        lines.append(f"- `{record['id']}` {req.get('prompt', '')[:70]} "
                     f"({req.get('style')}/{req.get('palette')}, "
                     f"{len(record.get('artifacts', []))} artifact(s))")
    return "\n".join(lines) + "\n"


def top_prompts(records, limit=5):
    counts = Counter(r["request"].get("prompt", "") for r in records)
    return [{"prompt": p, "count": c} for p, c in counts.most_common(limit)]
