"""Regression checks for the catalog importer and release archives."""

from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from package import ROOT, PLUGIN, SKILL, validate, zip_files
from refresh_catalog import SITE, collect, describe, existing_catalog, write_catalog


def site(*rows):
    def recipe_link(slug):
        return f'<article class="recipe-row"><h4><a href="/recipes/{slug}">{slug}</a></h4></article>'

    def skill_card(name, url, role):
        return (
            f'<li class="resource-card"><span class="role-badge">{role}</span>'
            f'<h3><a href="{url}">{name}</a></h3><p>Test the delivered workflow.</p>'
            '<p class="resource-note">Upstream documents Codex.</p></li>'
        )

    files = {
        f"{SITE}/sitemap.xml": '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{SITE}/recipes/{slug}</loc></url>" for slug, _ in rows)
        + "</urlset>",
        f"{SITE}/": '<section class="recipe-group" id="category-qa">'
        '<header class="group-heading"><h3>QA</h3></header>'
        + "".join(recipe_link(slug) for slug, _ in rows)
        + "</section>",
    }
    for slug, skills in rows:
        cards = "".join(skill_card(*skill) for skill in skills)
        files[f"{SITE}/recipes/{slug}"] = (
            f'<header class="recipe-heading"><h1>{slug}</h1><p>Project brief.</p></header>'
            f'<ul class="resource-cards">{cards}</ul>'
        )
    return files


class RefreshTest(unittest.TestCase):
    primary = ("First skill", "https://example.org/first", "Skill")
    second = ("Second skill", "https://example.org/second", "Skill")
    library = ("A library", "https://example.org/library", "Repository")

    def test_new_recipe_removed_skill_changed_link_and_unchanged(self):
        old = collect(site(("original", [self.primary, self.second, self.library])).__getitem__)
        updated = ("First skill", "https://example.org/current", "Skill")
        fetch = site(("original", [updated, self.library]), ("new", [self.second])).__getitem__
        new = collect(fetch)
        summary = describe(old, new)
        self.assertIn("Added [new]", summary)
        self.assertIn("Changed [original]", summary)
        self.assertIn("example.org/first", summary)
        self.assertIn("example.org/current", summary)
        self.assertIn("Previous **[Second skill]", summary)
        self.assertNotIn("A library", new["catalog/qa.md"])
        self.assertEqual(new, collect(fetch))
        self.assertIn("No changes", describe(new, collect(fetch)))

    def test_failed_refresh_retains_last_good_catalog(self):
        pages = site(("valid", [self.primary]), ("bad", [self.second]))
        old = collect(pages.__getitem__)
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            write_catalog(directory, {}, old)
            def unavailable(url):
                if url.endswith("/bad"):
                    raise ValueError("Site unavailable")
                return pages[url]
            with self.assertRaisesRegex(ValueError, "Site unavailable"):
                write_catalog(directory, old, collect(unavailable))
            self.assertEqual(old, existing_catalog(directory))

    def test_rejects_incomplete_site(self):
        pages = site(("valid", [self.primary]))
        pages[f"{SITE}/"] = "<html><h1>Maintenance</h1></html>"
        with self.assertRaisesRegex(ValueError, "No recipe categories"):
            collect(pages.__getitem__)

    def test_archives_are_repeatable_and_contained(self):
        manifest = validate()
        self.assertEqual("skillwhisk", manifest["name"])
        files = [p for p in SKILL.rglob("*") if p.is_file()]
        with tempfile.TemporaryDirectory() as temp:
            a, b = (Path(temp) / name for name in ("one.zip", "two.zip"))
            for destination in (a, b):
                zip_files(destination, SKILL.parent, files, "skillwhisk/LICENSE")
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with ZipFile(a) as payload:
                self.assertIn("skillwhisk/SKILL.md", payload.namelist())
                self.assertIn("skillwhisk/references/catalog-index.md", payload.namelist())
                self.assertNotIn("skillwhisk/plugin.json", payload.namelist())


if __name__ == "__main__":
    unittest.main()
