"""Install history within the live ae-studio closure without replacing other scripts."""
from pathlib import Path
import re

def wire(html):
    src = Path(__file__).parent
    for ext, marker in [('js', 'window.__studioDebug='), ('css', '</head>')]:
        payload = (src / f'recent_sounds.{ext}').read_text().strip()
        if ext == 'css':
            payload = '<style id="sae-recent-css">\n' + payload + '\n</style>'
        else:
            payload = '/* <sae-recent> */\n' + payload + '\n/* </sae-recent> */'
        start, end = payload.splitlines()[0], payload.splitlines()[-1]
        if start in html:
            html = re.sub(re.escape(start)+'.*?'+re.escape(end)+'\n?', '', html, flags=re.S)
        if html.count(marker) != 1:
            raise ValueError(marker)
        html = html.replace(marker, payload + '\n' + marker)
    marker = 'function renderCount(){'
    if html.count(marker) != 1:
        raise ValueError(marker)
    if 'captureRecentSounds(ids);' not in html:
        pos = html.index(';',html.index('const ids=onIds()',html.index(marker))) + 1
        html = html[:pos] + '\n captureRecentSounds(ids);' + html[pos:]
    return html

if __name__ == '__main__':
    app = Path(__file__).resolve().parents[1] / 'index.html'
    app.write_text(wire(app.read_text()))
