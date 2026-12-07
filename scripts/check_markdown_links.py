"""Fail on broken local file links in project Markdown documents."""
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


def main():
    root = Path(__file__).resolve().parents[1]
    checked, errors = 0, []
    files = [root/'README.md', *(root/'docs').rglob('*.md'), *(root/'data').rglob('*.md')]
    for file in files:
        content = re.sub(r'```.*?```', '', file.read_text(encoding='utf-8'), flags=re.S)
        for link in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', content):
            link = link.strip().strip('<>')
            url = urlsplit(link)
            if url.scheme or url.netloc or not url.path:
                continue
            checked += 1
            if not (file.parent/unquote(url.path)).is_file():
                errors.append(f'{file.relative_to(root)}: {link}')
    if errors:
        raise SystemExit('Broken Markdown links:\n'+'\n'.join(errors))
    print(f'Markdown relative file links: {checked} checked, 0 broken')


if __name__ == '__main__':
    main()
