"""Build starters.html from the AzureArchitecture checkout's public README."""

import argparse
import re
from collections import defaultdict
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import urlsplit


SITE = Path(__file__).resolve().parents[1]
REPO = "https://github.com/cterpening/AzureArchitecture/blob/main/"
LINK = re.compile(r"\[([^\]]+)\]\(([^\s)]+)\)")


def repository_url(target, root):
    path, _, fragment = target.partition("#")
    if not re.fullmatch(r"[\w.-]+(?:/[\w.-]+)*", path) or any(
        part in (".", "..") for part in path.split("/")
    ):
        raise ValueError(f"Invalid repository link: {target}")
    if fragment and not re.fullmatch(r"[\w-]+", fragment):
        raise ValueError(f"Invalid link fragment: {target}")
    if not (root / path).is_file():
        raise ValueError(f"Missing repository file: {path}")
    return REPO + target


def source_links(cell, root):
    parts = []
    for entry in cell.split(" · "):
        link = LINK.fullmatch(entry)
        if not link:
            if not entry or any(char in entry for char in "[]<>"):
                raise ValueError(f"Invalid source cell: {cell}")
            parts.append(escape(entry))
            continue
        label, target = link.groups()
        url = urlsplit(target)
        if not url.scheme:
            target = repository_url(target, root)
        elif url.scheme != "https" or url.netloc != "learn.microsoft.com":
            raise ValueError(f"Unexpected source URL: {target}")
        parts.append(f'<a href="{escape(target)}">{escape(label)}</a>')
    return " · ".join(parts)


def read_index(readme):
    text = readme.read_text(encoding="utf-8")
    index = re.split(r"^## Current Index\s*$", text, flags=re.MULTILINE)
    if len(index) != 2:
        raise ValueError("Expected a single Current Index section")
    index = re.split(r"^## ", index[1], maxsplit=1, flags=re.MULTILINE)[0]
    groups = {}
    category = None
    for line in index.splitlines():
        if line.startswith("### "):
            category = line[4:].strip()
            if not category or category in groups:
                raise ValueError(f"Invalid category heading: {line}")
            groups[category] = []
        elif category and line.strip() and line not in ("| Starter | Source |", "| --- | --- |"):
            cells = line.split("|")
            if len(cells) != 4 or cells[0] or cells[-1]:
                raise ValueError(f"Invalid index row: {line}")
            starter = LINK.fullmatch(cells[1].strip())
            if not starter or not re.fullmatch(r"[a-z0-9_-]+/[a-z0-9_-]+/README\.md", starter[2]):
                raise ValueError(f"Invalid starter link: {line}")
            name, path = starter.groups()
            url = repository_url(path, readme.parent)
            groups[category].append((name, url, source_links(cells[2].strip(), readme.parent)))
    # Use the published index's navigation to catch missing or renamed categories.
    anchors = {name: target[1:] for name, target in LINK.findall(index.split("### ", 1)[0])
               if target.startswith("#")}
    if not groups or groups.keys() != anchors.keys() or not all(groups.values()):
        raise ValueError("Index navigation and category tables disagree")
    if len(set(anchors.values())) != len(anchors) or not all(
        re.fullmatch(r"[a-z0-9-]+", anchor) for anchor in anchors.values()
    ):
        raise ValueError("Invalid category anchors")
    return groups, anchors


def build(readme):
    groups, anchors = read_index(readme)
    destinations = defaultdict(set)
    for rows in groups.values():
        for name, url, _ in rows:
            destinations[name].add(url)

    nav = []
    sections = []
    for category, rows in groups.items():
        label, anchor = escape(category), anchors[category]
        nav.append(f'<li><a href="#{anchor}">{label}</a></li>')
        sections.extend([
            f'<section class="directory-group" aria-labelledby="{anchor}">',
            f'<div class="group-heading"><h2 id="{anchor}">{label}</h2><a href="#categories">All categories</a></div>',
            '<table><thead><tr><th scope="col">Starter</th><th scope="col">Source</th></tr></thead><tbody>',
        ])
        for name, url, sources in rows:
            folder = url[len(REPO):-len("/README.md")]
            detail = f'<small>{escape(folder)}</small>' if len(destinations[name]) > 1 else ""
            sections.append(
                f'<tr class="directory-row"><th scope="row"><a class="starter-title" '
                f'href="{escape(url)}">{escape(name)}</a>{detail}</th><td class="sources">{sources}</td></tr>'
            )
        sections.append("</tbody></table></section>")
    template = Template(Path(__file__).with_name("directory-template.html").read_text(encoding="utf-8"))
    return template.substitute(
        starter_count=len({url for urls in destinations.values() for url in urls}),
        category_count=len(groups), navigation="\n".join(nav), sections="\n".join(sections),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("readme", type=Path, help="path to the AzureArchitecture root README.md")
    args = parser.parse_args()
    html = build(args.readme.resolve())
    (SITE / "starters.html").write_bytes(html.encode("utf-8"))
