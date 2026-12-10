"""Publish reviewed gaps and guidance for the articles in the site's Browse snapshot."""

import argparse
import json
from pathlib import Path

from build_directory import REPO, SITE, read_index


def build(inventory_path):
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    if inventory["schema_version"] != 1:
        raise ValueError("Unsupported architecture inventory schema")
    prefix = "window.ARCHITECTURES = "
    catalog = (SITE / "catalog.js").read_text(encoding="utf-8").strip()
    if not catalog.startswith(prefix) or not catalog.endswith(";"):
        raise ValueError("Unrecognized Browse snapshot")
    visible = {entry["url"].rstrip("/") for entry in json.loads(catalog[len(prefix):-1])}
    groups, _ = read_index(inventory_path.parent.parent / "README.md")
    names = {}
    for rows in groups.values():
        for name, url, _ in rows:
            names.setdefault(url, name)
    paths = {entry["path"].strip("/") for entry in inventory["catalog"]}
    result = []
    for article in inventory["articles"]:
        url = article["url"].rstrip("/")
        if url not in visible:
            continue
        if article["implementation"] == "not_applicable" and article["kind"] == "guidance":
            result.append({"source": url, "status": "guidance"})
        elif article["implementation"] == "planned":
            review = article["scenario_review"]
            status = review["outcome"]
            if article["kind"] != "architecture" or status not in {"related_only", "no_matching_starter_found"}:
                raise ValueError(f"Unexpected planned review for {url}")
            next_step = review["next_step"].strip()
            candidates = review["candidate_paths"]
            if not next_step or bool(candidates) != (status == "related_only"):
                raise ValueError(f"Incomplete review for {url}")
            row = {"source": url, "status": status, "nextStep": next_step}
            if candidates:
                row["related"] = []
                for path in dict.fromkeys(candidates):
                    link = f"{REPO}{path}/README.md"
                    if path not in paths or link not in names:
                        raise ValueError(f"Unknown candidate folder {path} for {url}")
                    row["related"].append({"name": names[link], "url": link})
            result.append(row)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path, help="Path to catalog/architecture-center-inventory.json")
    args = parser.parse_args()
    payload = json.dumps(build(args.inventory.resolve()), separators=(",", ":"), ensure_ascii=True)
    (SITE / "worklist.js").write_bytes(f"window.ROADMAP_WORKLIST = {payload};\n".encode("utf-8"))
