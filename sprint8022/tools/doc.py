"""Fetch one MySQL 8.0 manual page and print its body as plain text (cached, offline friendly).

Usage:
    python3 -B tools/doc.py https://dev.mysql.com/doc/refman/8.0/en/binary-varbinary.html
    python3 -B tools/doc.py binary-varbinary.html --grep "8.0.2[3-9]" --context 2
    python3 -B tools/doc.py create-table.html --max 400

The refman/8.0 pages are a rolling manual: later 8.0.x additions appear on them.
Anything marked "8.0.23 and later" (or later) must be treated as NOT in 8.0.22.
"""
import argparse, hashlib, html, re, subprocess, sys, urllib.request
from pathlib import Path

CACHE = Path('/tmp/mysql8022-docs')
BASE = 'https://dev.mysql.com/doc/refman/8.0/en/'


def fetch(url):
    CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode()).hexdigest()[:16]
    f = CACHE / (re.sub(r'[^a-z0-9]+', '-', url.rsplit('/', 1)[-1].lower())[:60] + '-' + key + '.txt')
    if f.is_file():
        return f.read_text(encoding='utf-8')
    try:
        raw = subprocess.run(['curl', '-sS', '-L', '--max-time', '60', url], capture_output=True,
                             check=True).stdout.decode('utf-8', 'replace')
    except Exception:
        req = urllib.request.Request(url, headers={'User-Agent': 'curl/8.7.1'})
        raw = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
    m = re.search(r'<div class="section"', raw)
    body = raw[m.start():] if m else raw
    body = re.split(r'<div class="footer"|</body>', body)[0]
    body = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', body, flags=re.S)
    body = re.sub(r'<(h[1-6]|p|div|li|tr|pre|br)[^>]*>', '\n', body)
    body = re.sub(r'<td[^>]*>|<th[^>]*>', ' | ', body)
    body = re.sub(r'<[^>]+>', '', body)
    body = html.unescape(body)
    body = re.sub(r'[ \t\xa0]+', ' ', body)
    body = re.sub(r'\n\s*\n\s*\n+', '\n\n', body)
    body = '\n'.join(l.strip() for l in body.splitlines())
    text = 'URL: ' + url + '\n' + body.strip() + '\n'
    f.write_text(text, encoding='utf-8')
    return text


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('page', help='full URL or page file name such as create-table.html')
    p.add_argument('--grep', help='regex; print only matching lines with --context')
    p.add_argument('--context', type=int, default=1)
    p.add_argument('--max', type=int, default=0, help='max characters to print (0 = no limit)')
    p.add_argument('--lines', help='print a line range such as 120:200')
    a = p.parse_args()
    url = a.page if a.page.startswith('http') else BASE + a.page
    text = fetch(url)
    if a.grep:
        lines = text.splitlines()
        want = set()
        for i, l in enumerate(lines):
            if re.search(a.grep, l, re.I):
                want.update(range(max(0, i - a.context), min(len(lines), i + a.context + 1)))
        out = '\n'.join(lines[i] for i in sorted(want))
    elif a.lines:
        s, _, e = a.lines.partition(':')
        out = '\n'.join(text.splitlines()[int(s) - 1:int(e or s)])
    else:
        out = text
    if a.max and len(out) > a.max:
        out = out[:a.max] + '\n...[truncated, rerun with --lines or --grep]'
    sys.stdout.write(out + '\n')


if __name__ == '__main__':
    main()
