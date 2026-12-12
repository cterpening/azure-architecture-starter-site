"""Publish the unmapped pages and scenario runbooks from the Architecture Center inventory."""

import argparse
import json
import re
from pathlib import Path

from build_directory import LINK, REPO, SITE, read_index, repository_url


def read_runbooks(guide):
    runbooks = {}
    for line in guide.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        first_cell = line.split("|")[1].strip()
        if first_cell in {"Scenario and runbook", "---"}:
            continue
        links = LINK.findall(first_cell)
        if len(links) != 2 or links[1][0] != "Article" or not links[0][1].startswith("../"):
            raise ValueError(f"Invalid scenario and runbook in {guide.name}: {first_cell}")
        source = links[1][1].rstrip("/")
        if source in runbooks:
            raise ValueError(f"Duplicate validation runbook for {source}")
        runbooks[source] = repository_url(links[0][1][3:], guide.parent.parent)
    return runbooks


def planned_details(article, names, paths, runbook, root):
    url = article["url"]
    review = article["scenario_review"]
    status = review["outcome"]
    if article["kind"] != "architecture" or status not in {"related_only", "no_matching_starter_found"}:
        raise ValueError(f"Unexpected planned review for {url}")
    next_step = review["next_step"].strip()
    candidates = review["candidate_paths"]
    if not next_step or bool(candidates) != (status == "related_only"):
        raise ValueError(f"Incomplete review for {url}")
    details = {"status": status, "nextStep": next_step}
    if candidates:
        details["related"] = []
        for path in dict.fromkeys(candidates):
            link = f"{REPO}{path}/README.md"
            if path not in paths or link not in names:
                raise ValueError(f"Unknown candidate folder {path} for {url}")
            details["related"].append({"name": names[link], "url": link})
    if runbook:
        checks = review.get("verification", {})
        tests = (checks.get("terraform_test", ""), checks.get("bicep_test", ""))
        if (not candidates or not checks.get("local_checks", "").strip()
                or not checks.get("evidence_commit") or not all((root / test).is_file() for test in tests)):
            raise ValueError(f"Live validation runbook lacks related code or local evidence for {url}")
        details.update(status="awaiting_live_validation", runbook=runbook)
    return details


def build(inventory_path):
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    if inventory["schema_version"] != 1:
        raise ValueError("Unsupported architecture inventory schema")
    root = inventory_path.parent.parent
    groups, _ = read_index(root / "README.md")
    runbooks = read_runbooks(inventory_path.with_name("live-validation-requirements.md"))
    names = {}
    for rows in groups.values():
        for name, url, _ in rows:
            names.setdefault(url, name)
    paths = {entry["path"].strip("/") for entry in inventory["catalog"]}
    result = []
    seen = set()
    for article in inventory["articles"]:
        url = article["url"].rstrip("/")
        title = article["title"].strip()
        if not title or not re.fullmatch(r"https://learn\.microsoft\.com/en-us/azure/architecture(?:/[a-z0-9-]+)*", url):
            raise ValueError(f"Invalid article title or source: {url}")
        if url in seen:
            raise ValueError(f"Duplicate inventory article: {url}")
        seen.add(url)
        kind = article["kind"]
        implementation = article["implementation"]
        if (kind, implementation) in {("architecture", "catalog_mapped"), ("guidance", "guidance_mapped")}:
            continue
        if implementation == "not_applicable" and kind in {"guidance", "navigation"}:
            details = {"status": kind}
        elif implementation == "planned":
            details = planned_details(article, names, paths, runbooks.pop(url, None), root)
        else:
            raise ValueError(f"Unhandled {kind} article with status {implementation}: {url}")
        result.append({"source": url, "title": title, **details})
    if runbooks:
        raise ValueError(f"Runbooks outside the open worklist: {sorted(runbooks)}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path, help="Path to catalog/architecture-center-inventory.json")
    args = parser.parse_args()
    payload = json.dumps(build(args.inventory.resolve()), separators=(",", ":"), ensure_ascii=True)
    (SITE / "worklist.js").write_bytes(f"window.ROADMAP_WORKLIST = {payload};\n".encode("utf-8"))
