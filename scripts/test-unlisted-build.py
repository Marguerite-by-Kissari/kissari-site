"""Un article de recette non référencé reste public uniquement à son URL."""
from pathlib import Path
import json,os,shutil,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]

class UnlistedBuildTest(unittest.TestCase):
 def test_unlisted_page_excluded_from_catalogue_and_sitemap(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as d:
   root=Path(d);site=root/'site';site.mkdir()
   for name in ('content','layouts','static','data','assets'):shutil.copytree(ROOT/name,site/name)
   shutil.copy2(ROOT/'hugo.toml',site/'hugo.toml')
   folder=site/'content/blog/qa-non-referencee';folder.mkdir()
   (folder/'index.md').write_text('---\ntitle: "Fiction non referencee"\nslug: "qa-non-referencee"\ndate: "2020-01-01"\npublishDate: "2020-01-01T12:00:00+01:00"\ncategories: [actus]\nimage: "cover.png"\ndraft: false\nunlisted: true\n_build:\n  list: never\n  render: always\n---\n\nFiction.\n')
   (folder/'cover.png').write_bytes(bytes.fromhex('89504e470d0a1a0a')+b'fixture')
   out=root/'public';p=subprocess.run(['hugo','--source',str(site),'--destination',str(out)],capture_output=True,text=True,timeout=60);self.assertEqual(p.returncode,0,p.stderr)
   path='/blog/qa-non-referencee/';page=(out/path.lstrip('/')/'index.html').read_text();self.assertIn('noindex',page.lower())
   self.assertNotIn(path,(out/'blog/index.html').read_text());self.assertNotIn(path,(out/'sitemap.xml').read_text())
   data=json.loads((out/'blog/catalogue-editorial.json').read_text());self.assertNotIn(path,[x['path'] for x in data['articles']])
   shutil.rmtree(out/'atelier-article',ignore_errors=True)
   (out/'deployment.json').write_text(json.dumps({'source_commit':'0'*40}))
   import importlib.util
   spec=importlib.util.spec_from_file_location('production_checker',ROOT/'scripts/check-production-artifact.py');self.assertIsNotNone(spec);checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
   self.assertTrue(checker.check(out),'Les contrôles de production doivent accepter une page noindex sans lien entrant')
   blog=out/'blog/index.html';blog.write_text(blog.read_text()+'<a href="'+path+'">Lien interdit</a>')
   import contextlib,io
   with contextlib.redirect_stdout(io.StringIO()):
    self.assertFalse(checker.check(out),'Un lien entrant vers la page de recette doit échouer')
if __name__=='__main__':unittest.main(verbosity=2)
