"""Post-process paper.html so a heading or table caption never ends a page alone.

Wraps (caption paragraph + table) and (heading(s) + the next paragraph, figure or captioned table) in
<div class="keep">, which Chromium honours with break-inside: avoid (it ignores that property on <table> and
break-after on headings). Each pattern is limited to one element so it never swallows a whole section.
"""
import re
import sys

path = sys.argv[1]
html = open(path, encoding="utf-8").read()

CAP = r'<p><strong>Table \d+\.</strong>(?:(?!</p>).)*</p>\s*<table(?:(?!</table>).)*</table>'
# short tables stay whole with their caption; long ones (more than 8 rows) may split, header repeated
html = re.sub("(" + CAP + ")", lambda m: m.group(1) if m.group(1).count("<tr") > 9 else '<div class="keep">' + m.group(1) + "</div>",
              html, flags=re.S)

H = r'<h[1-3][^>]*>(?:(?!</?h[1-6]).)*</h[1-3]>\s*'                 # one heading
P = r'<p>(?:(?!</?p>|<h[1-6]).)*</p>'                                  # one paragraph
F = r'<figure>(?:(?!</figure>|<h[1-6]).)*</figure>'                    # one figure
K = r'<div class="keep">(?:(?!<div class="keep">|<h[1-6]).)*?</table></div>'  # one captioned table
html = re.sub("((?:" + H + ")+(?:" + P + "|" + F + "|" + K + "))", r'<div class="keep">\1</div>', html, flags=re.S)

open(path, "w", encoding="utf-8").write(html)
print("keep blocks:", html.count('<div class="keep">'))
