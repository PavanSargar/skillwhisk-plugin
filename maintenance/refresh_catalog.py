"""Build the bundled reference catalog from the public SkillWhisk site."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from html import escape
from pathlib import Path
import re
import sys
import time
from urllib.error import URLError
from urllib.parse import quote, urljoin, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "plugin/skillwhisk/skills/skillwhisk/references"
SITE = "https://skillwhisk.vercel.app"
RECIPE_PATH = re.compile(r"/recipes/([a-z0-9]+(?:-[a-z0-9]+)*)")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass(frozen=True)
class Skill:
    name: str
    source: str
    description: str
    notes: tuple[str, ...]
    optional: bool
    setup: str | None


@dataclass(frozen=True)
class Recipe:
    title: str
    description: str
    url: str
    skills: tuple[Skill, ...]


def fetch(url: str) -> str:
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": "SkillWhisk-Catalog/1.0"})
            with urlopen(request, timeout=16) as response:
                if urlsplit(response.geturl()).netloc != urlsplit(SITE).netloc:
                    raise ValueError(f"Unexpected redirect for {url}")
                body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    raise ValueError(f"Page too large: {url}")
                return body.decode("utf-8")
        except (URLError, TimeoutError) as error:
            if attempt == 2:
                raise ValueError(f"Could not fetch {url}: {error}") from error
            time.sleep(2**attempt)
    raise AssertionError("unreachable")


def source_url(value: str) -> str:
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError(f"Expected an upstream HTTPS link: {value!r}")
    if any(c.isspace() or ord(c) < 32 for c in value):
        raise ValueError(f"Invalid whitespace in upstream link: {value!r}")
    return quote(value, safe=":/%?&=#@!$'+,;~-._")


def recipe_slug(url: str) -> str | None:
    parsed = urlsplit(url)
    match = RECIPE_PATH.fullmatch(parsed.path)
    if match and parsed.netloc == urlsplit(SITE).netloc and parsed.scheme == "https":
        if not parsed.query and not parsed.fragment:
            return match.group(1)
    return None


def sitemap_recipes(xml: str) -> dict[str, str]:
    root = ElementTree.fromstring(xml)
    if root.tag.split("}")[-1] != "urlset":
        raise ValueError("Expected a URL sitemap")
    recipes = {}
    for location in root.findall("./{*}url/{*}loc"):
        url = (location.text or "").strip()
        if slug := recipe_slug(url):
            if slug in recipes:
                raise ValueError(f"Duplicate recipe in sitemap: {slug}")
            recipes[slug] = url
    if not recipes:
        raise ValueError("No recipe pages found in the sitemap")
    return recipes


def homepage_categories(html: str) -> dict[str, tuple[str, tuple[str, ...]]]:
    page = BeautifulSoup(html, "html.parser")
    categories = {}
    seen = set()
    for section in page.select("section.recipe-group[id^='category-']"):
        category = section["id"].removeprefix("category-")
        heading = section.select_one(".group-heading h3")
        slugs = tuple(
            slug
            for link in section.select("article.recipe-row h4 a[href]")
            if (slug := recipe_slug(urljoin(SITE, link["href"])))
        )
        if (
            not SLUG.fullmatch(category) or category in categories or not heading
            or not slugs or len(set(slugs)) != len(slugs) or seen.intersection(slugs)
        ):
            raise ValueError(f"Invalid or duplicate homepage category: {category}")
        seen.update(slugs)
        categories[category] = (heading.get_text(" ", strip=True), slugs)
    if not categories:
        raise ValueError("No recipe categories found on the homepage")
    return categories


def text(node, label: str) -> str:
    value = " ".join(node.get_text(" ", strip=True).split()) if node else ""
    if not value:
        raise ValueError(f"Missing {label}")
    return value


def parse_recipe(url: str, html: str) -> Recipe:
    page = BeautifulSoup(html, "html.parser")
    title = text(page.select_one(".recipe-heading h1"), f"title on {url}")
    description = text(page.select_one(".recipe-heading p"), f"description on {url}")
    cards = page.select("ul.resource-cards > li.resource-card")
    if not cards:
        raise ValueError(f"Missing resource cards on {url}")
    skills = []
    seen = set()
    for card in cards:
        roles = [text(tag, f"resource role on {url}") for tag in card.select(".role-badge")]
        if not roles:
            raise ValueError(f"Missing resource role on {url}")
        if "Skill" not in roles:
            continue
        heading = card.select_one("h3 a[href]")
        name = text(heading, f"skill name and link on {url}")
        source = source_url(heading["href"])
        if source in seen:
            continue
        seen.add(source)
        setup = card.select_one("a.setup-link[href]")
        skills.append(Skill(
            name=name,
            source=source,
            description=text(card.select_one("h3 + p"), f"description of {name} on {url}"),
            notes=tuple(text(note, f"note on {url}") for note in card.select("p.resource-note")),
            optional="Optional" in roles,
            setup=source_url(setup["href"]) if setup else None,
        ))
    return Recipe(title, description, url, tuple(skills))


def md(value: str) -> str:
    return re.sub(r"([\\`*_[\]~#|])", r"\\\1", escape(value, quote=False))


def render(
    categories: dict[str, tuple[str, tuple[str, ...]]], recipes: dict[str, Recipe]
) -> dict[str, str]:
    index = [
        "# SkillWhisk catalog",
        "",
        f"{len(recipes)} recipes in {len(categories)} categories. Open the closest category.",
        "Links lead to the original recipe or skill publisher. Compatibility notes are reported by SkillWhisk and may change upstream.",
        "",
    ]
    files = {}
    for category, (title, slugs) in categories.items():
        relative = f"catalog/{category}.md"
        index.append(f"- [{md(title)}]({relative}) · {', '.join(md(recipes[s].title) for s in slugs)}")
        lines = [f"# {md(title)}", "", "Recipe and skill metadata from SkillWhisk.", ""]
        for slug in slugs:
            recipe = recipes[slug]
            lines.extend([f"## [{md(recipe.title)}]({recipe.url})", "", md(recipe.description), ""])
            if not recipe.skills:
                lines.extend(["SkillWhisk lists no agent skills for this recipe.", ""])
                continue
            for skill in recipe.skills:
                optional = " **Optional.**" if skill.optional else ""
                notes = " ".join(md(note) for note in skill.notes)
                setup = f" [Publisher setup]({skill.setup})." if skill.setup else ""
                detail = f" {notes}" if notes else ""
                lines.append(
                    f"- **[{md(skill.name)}]({skill.source})**.{optional} "
                    f"{md(skill.description)}{detail}{setup}"
                )
            lines.append("")
        files[relative] = "\n".join(lines).rstrip() + "\n"
    files["catalog-index.md"] = "\n".join(index) + "\n"
    return files


def collect(read=fetch) -> dict[str, str]:
    urls = sitemap_recipes(read(f"{SITE}/sitemap.xml"))
    categories = homepage_categories(read(f"{SITE}/"))
    home_slugs = {slug for _, slugs in categories.values() for slug in slugs}
    if home_slugs != set(urls):
        raise ValueError(
            f"Homepage and sitemap disagree. Only on homepage: {sorted(home_slugs - set(urls))}. "
            f"Only in sitemap: {sorted(set(urls) - home_slugs)}."
        )

    def load(url: str) -> Recipe:
        return parse_recipe(url, read(url))

    with ThreadPoolExecutor(max_workers=6) as pool:
        recipes = dict(zip(urls, pool.map(load, urls.values())))
    if not any(recipe.skills for recipe in recipes.values()):
        raise ValueError("No skills found across the recipe catalog")
    return render(categories, recipes)


def existing_catalog(references: Path) -> dict[str, str]:
    generated = [*references.glob("catalog/*.md"), *references.glob("catalog-index.md")]
    return {path.relative_to(references).as_posix(): path.read_text() for path in generated}


def write_catalog(references: Path, previous: dict[str, str], fresh: dict[str, str]) -> None:
    for relative, content in fresh.items():
        if previous.get(relative) != content:
            path = references / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
    for relative in previous.keys() - fresh.keys():
        (references / relative).unlink()


def describe(old: dict[str, str], new: dict[str, str]) -> str:
    def entries(files: dict[str, str]) -> dict[str, dict[str, set[str]]]:
        result = {}
        for path, content in files.items():
            if not path.startswith("catalog/"):
                continue
            for line in content.splitlines():
                if line.startswith("## ["):
                    recipe = result.setdefault(line, {"skills": set()})
                elif line.startswith("- **["):
                    recipe["skills"].add(line)
        return result

    before, after = entries(old), entries(new)
    lines = ["Catalog changes", ""]
    for heading in sorted(after.keys() - before.keys()):
        lines.append(f"- Added {heading[3:]}")
    for heading in sorted(before.keys() - after.keys()):
        lines.append(f"- Removed {heading[3:]}")
    for heading in sorted(before.keys() & after.keys()):
        old_skills = before[heading]["skills"]
        new_skills = after[heading]["skills"]
        if old_skills == new_skills:
            continue
        lines.append(f"- Changed {heading[3:]}")
        for item in sorted(old_skills - new_skills):
            lines.append(f"  - Previous {item[2:]}")
        for item in sorted(new_skills - old_skills):
            lines.append(f"  - New {item[2:]}")
    if len(lines) == 2:
        lines.append("- Updated recipe descriptions, order, or category metadata." if old != new else "- No changes.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare with the site without writing.")
    parser.add_argument("--summary", type=Path, help="Write a Markdown change summary to this path.")
    args = parser.parse_args()
    try:
        previous = existing_catalog(REFERENCES)
        fresh = collect()
        summary = describe(previous, fresh)
        if args.summary:
            args.summary.write_text(summary)
        elif previous == fresh:
            print("Catalog up to date.")
        else:
            print(summary)
        if args.check:
            return int(previous != fresh)
        write_catalog(REFERENCES, previous, fresh)
        return 0
    except (OSError, ValueError, ElementTree.ParseError) as error:
        print(f"Catalog refresh failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
