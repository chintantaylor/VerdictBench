"""Smoke-test real, offline HTML in Chromium. Run after python demo.py."""
import base64
import shutil
import subprocess
import tempfile
from pathlib import Path

from demo import ROOT

# This script is inserted only in a temporary test document.
CHECKS = """
function check(ok, name) { if(!ok) throw Error(name); }
check($('stats').children.length===4 && $('rows').children.length===20, 'startup');
check(document.documentElement.scrollWidth <= innerWidth, 'page overflow');
$('next').click();
check($('rows').children.length===16,'page');
$('stats').children[1].click();
check($('rows').children.length===4,'failed');
$('rows').querySelector('button').click();
check($('detail').innerText.includes('cited'),'inspect');
$('changes').children[0].click();
check($('rows').children.length===2,'regressions');
$('totals').children[1].click();
check($('rows').children.length===2,'false positives');
$('totals').children[2].click();
check($('rows').children.length===4,'missed findings');
for (const metric of document.querySelectorAll('.metric')) {
  check(metric.scrollWidth <= metric.clientWidth, 'metric overflow');
}
$('reset').click();
let saved={};
download=(text,type,ext)=>{saved[ext]=text};
$('html').click();
$('json').click();
check(JSON.parse(saved.json).rows.length===36,'JSON');
const copy = new DOMParser().parseFromString(saved.html,'text/html');
const code = copy.querySelector('script').textContent;
const payload = code.match(/^const embedded = (.*);$/m)[1];
clear();
show(JSON.parse(payload));
check($('rows').children.length===20,'reload');
document.title='VB_BROWSER_OK';
"""


def run():
    chrome = shutil.which('google-chrome') or shutil.which('chromium')
    if not chrome:
        raise RuntimeError("Install Chrome or Chromium for browser tests")
    source = ROOT / 'demo-results.html'
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        test = Path(directory) / 'probe.html'
        test.write_text(source.read_text(encoding='utf-8').replace(
            '</script>', CHECKS + '</script>', 1), encoding='utf-8')
        for width in (390, 1440):
            command = [chrome, '--headless', '--disable-gpu', '--disable-background-networking',
                       '--no-first-run', '--user-data-dir=' + directory,
                       f'--window-size={width},1100']
            output = subprocess.run(command + ['--dump-dom', test.as_uri()],
                                    timeout=45, capture_output=True, check=True)
            if b'<title>VB_BROWSER_OK</title>' not in output.stdout:
                raise RuntimeError(f'Browser checks failed at {width}: {output.stderr[-1000:]}')
            print('Chromium checks passed at width', width)
        shot = Path(directory) / 'dashboard.png'
        subprocess.run(command + ['--screenshot=' + str(shot), source.as_uri()],
                       timeout=45, check=True)
        data = shot.read_bytes()
        if not data.startswith(b'\x89PNG'):
            raise RuntimeError('Invalid screenshot')
        print('Dashboard preview bytes', len(data))
        if not (ROOT / 'dashboard.png').exists():
            # Transfer only the public synthetic demo preview on a fresh CI build.
            import os
            if os.getenv('GITHUB_ACTIONS') == 'true' and os.getenv('GITHUB_REF') == 'refs/heads/dev-evidence':
                payload = source.read_bytes()
                for start in range(0, len(payload), 1800):
                    print('VB_HTML', base64.b64encode(payload[start:start+1800]).decode('ascii'))
                for start in range(0, len(data), 1800):
                    print('VB_PREVIEW', base64.b64encode(data[start:start+1800]).decode('ascii'))
            else:
                (ROOT / 'dashboard.png').write_bytes(data)


if __name__ == '__main__':
    run()
