#!/bin/bash
# Build the paper from paper.md with pandoc + citeproc (APA style):
#   paper.docx (Word, editable), paper.html -> paper.pdf (via Chromium), paper.tex (for Overleaf).
set -e
cd "$(dirname "$0")"
pandoc paper.md --citeproc --csl apa.csl --resource-path=.:../figures -o paper.docx
pandoc paper.md --citeproc --csl apa.csl --mathml -s --css paper.css --embed-resources --resource-path=. -o paper.html
pandoc paper.md --citeproc --csl apa.csl -s -o paper.tex
python3 keep_together.py paper.html
node -e "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file://'+process.cwd()+'/paper.html');await p.pdf({path:'paper.pdf',format:'Letter',printBackground:true});await b.close();})()"
