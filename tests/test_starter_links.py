import json
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright


SITE = (Path(__file__).resolve().parents[1] / "index.html").as_uri()
HUB = "https://learn.microsoft.com/en-us/azure/architecture/networking/architecture/hub-spoke"
REPO = "https://github.com/cterpening/AzureArchitecture/blob/main"
README = f"{REPO}/networking/hub-spoke-topology/README.md"


class StarterLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(channel="chromium")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def open_mapping(self, **fields):
        page = self.browser.new_page()
        self.addCleanup(page.close)
        coverage = [{"source": HUB, "status": "mapped", "formats": ["Terraform", "Bicep"], **fields}]
        page.route("**/coverage.js", lambda route: route.fulfill(
            content_type="text/javascript", body="window.STARTER_COVERAGE = " + json.dumps(coverage)
        ))
        page.goto(SITE)
        page.locator("#coverage").select_option("mapped")
        return page

    def test_full_catalog_and_folder_guide_without_javascript(self):
        page = self.browser.new_page(java_script_enabled=False)
        self.addCleanup(page.close)
        page.goto(SITE)
        start = page.locator("#starters")
        catalog = start.get_by_role("link", name="Browse all starters on GitHub")
        self.assertTrue(catalog.is_visible())
        self.assertEqual(catalog.get_attribute("href"), "https://github.com/cterpening/AzureArchitecture#current-index")
        self.assertEqual(start.locator("code").all_text_contents(), ["terraform/", "bicep/"])
        for folder in ("AVM_Terraform/", "AVM_Bicep/"):
            self.assertTrue(page.locator("#checks").get_by_text(folder, exact=True).is_visible())
        page.get_by_role("link", name="Browse all starters", exact=True).click()
        links = page.locator(".starter-title:visible").evaluate_all("(links) => links.map(link => link.href)")
        self.assertIn(README, links)
        self.assertIn(f"{REPO}/web/wordpress-aks/README.md", links)
        self.assertIn(f"{len(set(links))} Terraform and Bicep starters", page.locator("main header").inner_text())

    def test_directory_search_and_clear(self):
        page = self.browser.new_page()
        self.addCleanup(page.close)
        page.goto(SITE)
        page.get_by_role("navigation", name="Main navigation").get_by_text("Starters", exact=True).click()
        search = page.get_by_label("Search the directory")
        search.fill("WordPress Kubernetes")
        self.assertEqual(page.locator(".starter-title:visible").get_attribute("href"), f"{REPO}/web/wordpress-aks/README.md")
        search.fill("no-such-starter-in-the-index")
        self.assertIn("No matching entries", page.locator("#directory-count").inner_text())
        page.get_by_role("button", name="Clear search").click()
        self.assertTrue(page.get_by_role("link", name="Responsible AI Dashboard Infrastructure").is_visible())

    def test_all_published_mappings_appear_in_roadmap(self):
        page = self.browser.new_page()
        self.addCleanup(page.close)
        page.goto(SITE)
        mappings = page.evaluate("window.STARTER_COVERAGE")
        expected = {row["source"]: [starter["url"] for starter in row["starters"]] for row in mappings}
        self.assertTrue(any(row["kind"] == "guidance" for row in mappings))
        page.locator("#coverage").select_option("mapped")
        found = {}
        while True:
            for card in page.locator("#result-list article").all():
                source = card.locator("h3 a").get_attribute("href").rstrip("/")
                self.assertNotIn(source, found)
                found[source] = card.locator(".starter-link").evaluate_all("(links) => links.map(link => link.href)")
            if page.locator("#next").is_disabled():
                break
            page.locator("#next").click()
        self.assertEqual(found, expected)

    def test_single_starter_in_featured_card_and_filtered_results(self):
        page = self.open_mapping(starters=[{"name": "Hub-spoke topology", "url": README}],
                                 scope="Peering was tested locally.")
        self.assertTrue(page.locator("#result-list").get_by_text("Peering was tested locally.").is_visible())
        for card in (page.locator("#hub-spoke-starter"), page.locator("#result-list .result")):
            self.assertEqual(card.locator("a", has_text="View starter on GitHub").get_attribute("href"), README)
            self.assertEqual(card.locator(f'a[href="{HUB}"]').count(), 1)
        self.assertEqual(page.locator(".card:not(#hub-spoke-starter) .starter-link").count(), 0)
        page.locator("#coverage").select_option("unmapped")
        self.assertEqual(page.locator("#result-list .starter-link").count(), 0)

    def test_reviewed_worklist_filters_and_links(self):
        page = self.browser.new_page()
        self.addCleanup(page.close)
        page.goto(SITE + "?coverage=open#roadmap")
        self.assertEqual(page.locator("#coverage").input_value(), "open")
        worklist = {r["source"]: r for r in page.evaluate("window.ROADMAP_WORKLIST")}
        mapped = {r["source"] for r in page.evaluate("window.STARTER_COVERAGE")}
        browse = {r["url"].rstrip("/") for r in page.evaluate("window.ARCHITECTURES")}
        self.assertTrue(worklist.keys() <= browse)
        self.assertFalse(worklist.keys() & mapped)
        for status in ("related_only", "no_matching_starter_found", "guidance"):
            page.locator("#coverage").select_option(status)
            expected = {url: row for url, row in worklist.items() if row["status"] == status}
            found = set()
            while True:
                for card in page.locator("#result-list article").all():
                    url = card.locator("h3 a").get_attribute("href").rstrip("/")
                    self.assertNotIn(url, found)
                    found.add(url)
                    row = expected[url]
                    self.assertEqual(card.locator(".starter-link").count(), 0)
                    self.assertEqual(card.locator(".related-link").evaluate_all("(links) => links.map(a => a.href)"),
                                     [r["url"] for r in row.get("related", [])])
                    if status == "guidance":
                        self.assertEqual(card.locator(".tag").inner_text(), "Guidance only")
                        self.assertEqual(card.locator(".next-step").count(), 0)
                    else:
                        self.assertEqual(card.locator(".next-step").inner_text(), row["nextStep"])
                if page.locator("#next").is_disabled():
                    break
                page.locator("#next").click()
            self.assertEqual(found, set(expected))
        page.locator("#coverage").select_option("open")
        count = sum(row["status"] != "guidance" for row in worklist.values())
        if count:
            self.assertIn(f"of {count} entries", page.locator("#result-count").inner_text())

    def test_missing_malformed_or_stale_worklist_keeps_reviewed_mapping(self):
        for payload in ("", "window.ROADMAP_WORKLIST = {}", "window.ROADMAP_WORKLIST = " + json.dumps([
            None, {"source": HUB, "status": "no_matching_starter_found", "nextStep": "Stale review"},
            {"source": HUB + "-outside-browse", "status": "related_only", "nextStep": "Unlisted",
             "related": [{"name": "invalid", "url": "https://example.com"}]},
        ])):
            with self.subTest(payload=payload):
                page = self.browser.new_page()
                try:
                    page.route("**/worklist.js", lambda route: route.fulfill(content_type="text/javascript", body=payload))
                    page.goto(SITE)
                    page.locator("#query").fill("hub-spoke")
                    page.locator("#coverage").select_option("mapped")
                    self.assertTrue(page.locator(f'#result-list a[href="{HUB}"]').is_visible())
                    page.locator("#coverage").select_option("open")
                    self.assertEqual(page.locator("#result-list article").count(), 0)
                finally:
                    page.close()

    def test_multiple_matches_are_individually_named(self):
        other = f"{REPO}/networking/another-starter/README.md"
        entries = [{"name": "Hub-spoke topology", "url": README}, {"name": "Other topology", "url": other}]
        page = self.open_mapping(starters=entries)
        for card in (page.locator("#hub-spoke-starter"), page.locator("#result-list .result")):
            for entry in entries:
                link = card.get_by_role("link", name=f"View {entry['name']} on GitHub", exact=True)
                self.assertEqual(link.get_attribute("href"), entry["url"])

    def test_older_coverage_and_invalid_destinations_keep_the_learn_link(self):
        for fields in ({}, {"starters": [{"name": "Unrelated project", "url": "https://github.com/other"}]}):
            with self.subTest(fields=fields):
                page = self.open_mapping(**fields)
                self.assertEqual(page.locator(".starter-link").count(), 0)
                self.assertEqual(page.locator(f'#result-list a[href="{HUB}"]').count(), 1)
