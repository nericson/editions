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
                self.assertEqual(len([k for k in z.namelist() if k.endswith('.webp')]),46)
            self.assertIn('through us all! Amen.',(dest/'english.txt').read_text())
