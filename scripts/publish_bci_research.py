"""Install exactly the Rexzen Neural R0 research release onto a built Pages tree."""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
from pathlib import Path
import shutil
from urllib.parse import urlsplit, unquote

ROUTE='/research/bci/'
CANONICAL='https://rexzen.si'+ROUTE
ASSETS = ('index.html','technical.html','neural.css','wearable.svg','electrodes.svg','architecture.svg',
          'Rexzen-Neural-R0.pdf','Rexzen-Neural-R0-source.zip','benchmark.json','evidence.json')
RELATED = {'dense-4096/', 'dense-4096/black-cap-shell.webp', 'dense-4096/black-cap-array.webp'}
INSERT = '''
<section class="section wrap" id="neural-r0" aria-labelledby="neural-r0-title">
  <p class="eyebrow">Neural research</p>
  <h2 id="neural-r0-title">Rexzen Neural R0</h2>
  <p>See the black D4096 cap concept and its contact layout.</p>
  <p><a href="/research/bci/">Explore Rexzen Neural R0</a></p>
</section>
'''

class AssetLinks(HTMLParser):
    def __init__(self,text):
        super().__init__(); self.links=[]; self.feed(text)
    def handle_starttag(self,tag,attrs):
        self.links.extend(v for k,v in attrs if k in {'href','src'} and v)

def publish(release,root):
    src=Path(release)
    dst=Path(root)
    section=dst/'research'
    route=section/'bci'
    sitemap=dst/'sitemap.xml'
    index=section/'index.html'
    if route.exists() or route.is_symlink() or index.is_symlink() or sitemap.is_symlink():
        raise ValueError('expected an unused route and standard Pages files')
    seen={p.name for p in src.iterdir()}
    archived={'Rexzen-Neural-Investor.pptx', 'demo.html'}
    if seen!=set(ASSETS)|archived: raise ValueError(f'release asset mismatch: {seen.symmetric_difference(set(ASSETS)|archived)}')
    for name in ASSETS:
        path=src/name
        if not path.is_file() or path.is_symlink() or not path.stat().st_size:
            raise ValueError('invalid artifact: '+name)
        if path.suffix=='.html':
            for link in AssetLinks(path.read_text(encoding='utf-8')).links:
                url=urlsplit(link)
                if url.scheme or url.netloc or not url.path or url.path.startswith('/'):
                    continue
                if unquote(url.path) not in ASSETS and unquote(url.path) not in RELATED:
                    raise ValueError(f'{name}: invalid relative asset {link}')
    research=index.read_text(encoding='utf-8')
    urls=sitemap.read_text(encoding='utf-8')
    if 'id="neural-r0"' in research or research.count('</main>')!=1:
        raise ValueError('unexpected research-index structure')
    if CANONICAL in urls or urls.count('</urlset>')!=1:
        raise ValueError('unexpected sitemap structure')
    route.mkdir()
    for name in ASSETS: shutil.copyfile(src/name,route/name)
    index.write_text(research.replace('</main>', INSERT+'</main>',1),encoding='utf-8',newline='\n')
    sitemap.write_text(urls.replace('</urlset>',f'  <url><loc>{CANONICAL}</loc></url>\n</urlset>',1),encoding='utf-8',newline='\n')
    print(f'Published {len(ASSETS)} staged assets under {ROUTE}; updated research index and sitemap only')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('release',type=Path);p.add_argument('site',type=Path)
    args=p.parse_args();publish(args.release,args.site)
