"""Audit a local static build without sending network requests."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
import xml.etree.ElementTree as ET


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.titles, self.h1, self.descriptions = [], [], [], []
        self.active = None
        self.base = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ('title', 'h1'):
            target = self.titles if tag == 'title' else self.h1
            target.append('')
            self.active = target
        if tag == 'meta' and (a.get('name') or '').lower() == 'description':
            self.descriptions.append(a.get('content') or '')
        if tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        if tag == 'base' and self.base is None:
            self.base = a.get('href')

    def handle_data(self, data):
        if self.active:
            self.active[-1] += data

    def handle_endtag(self, tag):
        if tag in ('title', 'h1'):
            self.active = None


def audit(root, origin):
    files = {f.relative_to(root).as_posix(): f for f in root.rglob('*') if f.is_file()}
    issues, titles = [], {}
    site = urlsplit(origin)

    def check(source, url, sitemap=False):
        dest = urlsplit(url)
        if (dest.scheme, dest.netloc) != (site.scheme, site.netloc):
            if sitemap:
                issues.append(f'{source}: expected an absolute same-origin URL: {url}')
            return
        key = unquote(dest.path).lstrip('/')
        if key.endswith('/') or not key:
            key += 'index.html'
        if key not in files and key + '/index.html' not in files:
            issues.append(f'{source}: missing target {dest.path}')

    for name, f in sorted(files.items()):
        if not name.endswith('.html'):
            continue
        p = Page()
        p.feed(f.read_text(encoding='utf-8'))
        p.close()
        for label, values in [('title', p.titles), ('H1', p.h1), ('description', p.descriptions)]:
            if len(values) != 1 or not values[0].strip():
                issues.append(f'{name}: review {label} (expected one nonempty value)')
        if p.titles:
            title = ' '.join(p.titles[0].lower().split())
            if title and title in titles:
                issues.append(f'{name}: duplicate title with {titles[title]}')
            titles[title] = name
        base = urljoin(origin + '/' + name, p.base or '')
        for link in sorted(set(p.links)):
            try:
                check(name, urljoin(base, link))
            except ValueError:
                issues.append(f'{name}: malformed link {link}')
    if not any(n.endswith('.html') for n in files):
        issues.append('No HTML pages found')
    if 'sitemap.xml' not in files:
        issues.append('Missing sitemap.xml')
    else:
        try:
            xml = ET.parse(files['sitemap.xml']).getroot()
            entries = xml.findall('{*}url')
            if xml.tag.split('}')[-1] != 'urlset' or not entries:
                issues.append('Expected a nonempty sitemap urlset')
            for entry in entries:
                check('sitemap.xml', (entry.findtext('{*}loc') or '').strip(), True)
        except (ET.ParseError, ValueError) as exc:
            issues.append(f'Invalid sitemap: {exc}')
    return issues


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('origin', help='Example: https://example.com')
    args = parser.parse_args()
    site = urlsplit(args.origin)
    if not args.directory.is_dir() or site.scheme not in ('http', 'https') or not site.hostname or site.path not in ('', '/') or site.query or site.fragment:
        parser.error('Provide a build directory and HTTP(S) origin without a path')
    findings = audit(args.directory, args.origin.rstrip('/'))
    for item in findings:
        print(item)
    print(f'{len(findings)} findings')
    raise SystemExit(int(bool(findings)))
