"""Post-process paper.html so a heading or table caption never ends a page alone.

Wraps (heading + next block), (caption paragraph + table) and short tables in <div class="keep">, which Chromium
honours with break-inside: avoid (it ignores that property on <table> and break-after on headings).
"""
import re
import sys

path = sys.argv[1]
html = open(path, encoding="utf-8").read()
# caption paragraph ("Table N." in bold) followed by its table
html = re.sub(r'(<p><strong>Table \d+\.</strong>.*?</p>\s*<table.*?</table>)', r'<div class="keep">\1</div>', html, flags=re.S)
# a heading followed by its first paragraph, list, figure or div
html = re.sub(r'((?:<h[1-3][^>]*>.*?</h[1-3]>\s*)+(?:<p>.*?</p>|<ul>.*?</ul>|<ol>.*?</ol>|<figure.*?</figure>|<div class="keep">.*?</table></div>))',
              r'<div class="keep">\1</div>', html, flags=re.S)
open(path, "w", encoding="utf-8").write(html)
print("keep blocks:", html.count('<div class="keep">'))
