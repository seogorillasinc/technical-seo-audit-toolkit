import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from audit import audit


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.page = self.root / 'index.html'
        self.xml = self.root / 'sitemap.xml'
        self.html = '<title>Home</title><meta name="description" content="Example"><h1>Home</h1>'
        self.page.write_text(self.html)
        self.xml.write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://example.org/</loc></url></urlset>')

    def results(self):
        return audit(self.root, 'https://example.org')

    def test_clean(self):
        self.page.write_text(self.html + '<a href="/?a=2#top">Home</a><a href="https://other.org/">Other</a>')
        self.assertEqual(self.results(), [])

    def test_missing_link(self):
        self.page.write_text(self.html + '<a href="gone/">Old</a>')
        self.assertEqual(self.results(), ['index.html: missing target /gone/'])

    def test_missing_metadata(self):
        self.page.write_text('<p>Empty</p>')
        self.assertEqual(len(self.results()), 3)

    def test_duplicate(self):
        (self.root / 'second.html').write_text(self.html)
        self.assertIn('duplicate title', self.results()[0])

    def test_bad_xml(self):
        self.xml.write_text('<urlset>')
        self.assertIn('Invalid sitemap', self.results()[0])

    def test_stale_url(self):
        self.xml.write_text(self.xml.read_text().replace('org/</loc>', 'org/old/</loc>'))
        self.assertEqual(self.results(), ['sitemap.xml: missing target /old/'])
