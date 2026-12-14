# Technical SEO Audit Toolkit

Catch broken links and stale sitemap entries before deploying a static website. This Python script works offline against a local build folder. No API keys or third-party packages are needed.

## Run the audit

With Python 3.10 or newer, replace dist and the example origin with your build directory and website origin.

```sh
python3 audit.py ./dist https://example.org
python3 -m unittest -v
```

The process exits with 0 for a clean run, 1 for findings and 2 for invalid command arguments. Use the first command in CI after building the site.

## Example

If you remove a location page and leave a link to it on the homepage, you might see:

```text
index.html: missing target /old/
sitemap.xml: missing target /old/
2 findings
```

Update the link, regenerate the sitemap and run the audit again. Review any redirect separately on your deployed site.

## What to review

- Missing, empty or multiple titles, H1s and meta descriptions. These checks are editorial conventions.
- Repeated titles across HTML files, ignoring case and extra whitespace.
- Same-origin links pointing to missing files or directory indexes.
- Missing or malformed sitemap.xml and stale URLs in a single URL set.

## Limits

Use a trusted UTF-8 static export with .html files, a root-level sitemap.xml and directory index pages. The script skips external links and ignores query strings and fragments when checking file existence. It does not render JavaScript, test live HTTP responses, follow redirects or support sitemap indexes. Dynamic routes can produce false positives.

Maintained by [SEOGorillas](https://www.seogorillas.com/).
