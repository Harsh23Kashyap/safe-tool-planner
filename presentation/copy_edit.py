"""Apply reviewed copy edits to HTML text without changing scripts or saved data."""
from pathlib import Path
from html.parser import HTMLParser
import argparse, hashlib, json, re

REPLACEMENTS = {
    'What it set out to do.': 'Research question.',
    'Method in plain terms.': 'Method.',
    'What this application can establish': 'What the results show',
    'What this upgrade adds': 'What you can do here',
    'Provenance and an unrun next step': 'Sources and next experiment',
    'Scope, provenance and an unrun next step': 'Scope, sources and next experiment',
    'Scope and an unrun next step': 'Scope and next experiment',
    'This upgrade adds': 'This review tool adds',
    'This upgrade uses': 'This review tool uses',
    'This upgrade does not': 'This review tool does not',
    'reader-defined checks': 'your review checks',
    'reader-defined gates': 'your review requirements',
    'reader-defined tradeoff screening': 'screening tradeoffs against your limits',
    'A working selection & export desk': 'Compare bundles and export a selection',
    'This retrospective screen does not guarantee a budget for a new model.': 'These saved results do not guarantee the same budget will work for a new model.',
    'No visitor code, solver or compiler runs here.': 'The page replays saved checks; it does not run your code, a solver or a compiler.',
    'The JSON export includes the package version, data hash and claim IDs.': 'The JSON export includes the package version, data hash and claim IDs.',
    'The export is a JSON file with the package version, the data hash and the claim ids.': 'The JSON export includes the package version, data hash and claim IDs.',
    'The useful part is seeing exactly where those programs break.': 'Inspect where those programs give the wrong answer.',
    'The result is mixed, and the failure is useful.': 'The held-out results show where the gate failed.',
    'A priced observation. A wider conclusion.': 'What does another observation cost?',
    '0.0008 gained. The target failed.': '0.0008 gained, below the target.',
    'The useful question is what changed between preparation and commit.': 'Inspect what changed between preparation and commit.',
    'The same measured group outcomes can produce a different average when their proportions change.': 'Changing the group proportions changes the average, even when each group’s measured accuracy stays fixed.',
}

def replace_copy(text):
    result=text
    for old,new in sorted(REPLACEMENTS.items(), key=lambda item:len(item[0]), reverse=True):
        pattern=re.escape(old).replace(r'\ ',r'\s+')
        result=re.sub(pattern,lambda _:new,result)
    return result

class CopyEditor(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source=source; self.lines=[0]; self.stack=[]; self.edits=[]
        self.lines.extend(m.end() for m in re.finditer('\n',source))
    def handle_starttag(self,tag,attrs):
        if tag not in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'): self.stack.append(tag)
    def handle_endtag(self,tag):
        if tag in self.stack: self.stack=self.stack[:len(self.stack)-1-self.stack[::-1].index(tag)]
    def handle_data(self,text):
        if any(t in self.stack for t in ('script','style','pre','code','blockquote','svg')): return
        new=replace_copy(text)
        if new != text:
            assert re.findall(r'\d+(?:\.\d+)?',text)==re.findall(r'\d+(?:\.\d+)?',new), 'Numerical copy changed'
            line,col=self.getpos();start=self.lines[line-1]+col
            self.edits.append((start,start+len(text),new))
    def edited(self):
        self.feed(self.source); result=self.source
        for start,end,text in reversed(self.edits): result=result[:start]+text+result[end:]
        return result

def adapt_hero_figure(page):
    """Use a readable policy sequence when the full diagram is narrow."""
    marker = '<figure class="hero-figure">'
    if marker not in page:
        return page
    assert page.count(marker) == 1
    figure_start = page.index(marker)
    svg_end = page.index("</svg>", figure_start) + len("</svg>")
    compact = """
          <ol class="hero-gates">
            <li><strong>Inspect</strong><span>Check the input.</span></li>
            <li><strong>Transform</strong><span>Use the current version.</span></li>
            <li><strong>Export</strong><span>Confirm permission first.</span></li>
          </ol>
          <p class="hero-gates-note">The workflow can wait. Each gate still applies.</p>
"""
    styles = """
<style>
.hero-gates, .hero-gates-note { display: none; }
@media (max-width: 650px) {
  .hero-figure svg { display: none; }
  .hero-gates {
    display: grid;
    gap: 0.75rem;
    list-style: none;
    margin: 0;
    padding: 1rem;
  }
  .hero-gates li {
    display: grid;
    gap: 0.125rem;
    border-inline-start: 2px solid var(--accent);
    padding-inline-start: 0.75rem;
  }
  .hero-gates-note { display: block; padding-inline: 1rem; }
}
</style>
"""
    page = page[:svg_end] + compact + page[svg_end:]
    return page.replace("</head>", styles + "</head>", 1)

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('site');args=parser.parse_args();root=Path(args.site)
    assert (root/'index.html').is_file()
    changes=[]
    for path in sorted(root.rglob('*.html')):
        old=path.read_text();new=adapt_hero_figure(CopyEditor(old).edited())
        if new!=old:
            changes.append({'path':str(path.relative_to(root)),'before':digest(path),'after':hashlib.sha256(new.encode()).hexdigest()})
            path.write_text(new)
    # Only file inventories are refreshed; scientific records are never edited.
    for path in sorted(root.rglob('*manifest*.json'),key=lambda p:len(p.parts),reverse=True):
        try: data=json.loads(path.read_text())
        except (ValueError,UnicodeDecodeError): continue
        files=data.get('files',data) if isinstance(data,dict) else None
        if not isinstance(files,dict) or not files: continue
        if not all(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) and (path.parent/k).is_file() for k,v in files.items()): continue
        if any(k.endswith('.html') for k in files):
            for name in files: files[name]=digest(path.parent/name)
            path.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({'html_changes':changes,'scope':'Reviewed interface copy and responsive diagram treatment; scripts, data and research results preserved.'}))
if __name__=='__main__': main()
