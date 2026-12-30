"""Verify the aligned reader, portable source and continuous edition."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
import zipfile
from lxml import html, etree
from engine.parallel import build, ROOT

class ParallelReader(unittest.TestCase):
    def test_edition(self):
        source = ROOT / 'editions/pieper-reconstruction'
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            (dest/'source.xml').write_bytes((source/'source.xml').read_bytes())
            build(dest, source)
            dom = html.parse(str(dest/'parallel.html'),parser=html.HTMLParser(encoding='utf-8'))
            data = json.loads(dom.find('.//script[@id="data"]').text)
            self.assertEqual(list(map(int,data['pages'])),list(range(15,61)))
            for label,nums in data['subjects'].items():
                self.assertTrue(all(str(n) in data['pages'] for n in nums),label)
            records = [row for group in data['pages'].values() for row in group]
            self.assertEqual(len({r['id'] for r in records}),len(records))
            self.assertEqual(sum(r['k']=='t' for r in records),3)
            for lang,filename in [('en','source.xml'),('de','german.xml')]:
                root = etree.parse(str(source/filename))
                segs = root.findall('.//{*}body//{*}seg')
                normalize = lambda s: ''.join(s.split())
                wanted = normalize(''.join(''.join(el.itertext()) for el in segs))
                actual = normalize(''.join(html.fragment_fromstring(r[lang],create_parent=True).text_content()
                                           for r in records if r['k'] not in ('h','s','title')))
                self.assertEqual(wanted,actual)
            with zipfile.ZipFile(dest/'parallel-source.zip') as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(z.read("cover.jpg"), (source/"cover.jpg").read_bytes())
                self.assertEqual(len([k for k in z.namelist() if k.endswith('.webp')]),46)
            self.assertIn('through us all! Amen.',(dest/'english.txt').read_text())

    def test_print_layout(self):
        from subprocess import check_output
        from editions import SITE
        pdf = SITE / 'editions/pieper-reconstruction/edition.pdf'
        pages = check_output(['pdftotext', '-layout', str(pdf), '-'], text=True).split('\f')
        self.assertIn('Reconstruction', pages[0])
        self.assertFalse(pages[1].strip())
        self.assertIn('GPT-Astra 6.3', pages[2])
        self.assertIn('Contents', pages[3])
        self.assertIn('Historical Introduction', pages[4])
        self.assertIn('Note on the Text', pages[5])
        self.assertIn('After the War', pages[6])
        text = ' '.join(' '.join(pages[6:]).split())
        self.assertIn('(John 3:19 ET)', text)
        self.assertIn('(Isa 52:1, 7)', text)
        self.assertIn('(Isa 40:9–11)', text)
        self.assertTrue(text.endswith('through us all! Amen.'))
        self.assertNotIn('…', text)
        src = (pdf.parent / 'source.xml').read_text()
        count = src.count('.\u00a0.\u00a0.')
        self.assertGreater(count, 0)
        self.assertEqual(sum(' '.join(line.split()).count('. . .')
                             for page in pages[6:] for line in page.splitlines()), count)
        self.assertNotIn('pending scholarly review', ' '.join(pages))
