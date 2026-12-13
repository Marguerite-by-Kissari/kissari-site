"""Recette d'images et d'audio synthétiques dans une copie Hugo temporaire."""
import base64,shutil,subprocess,tempfile,unittest,wave
from html.parser import HTMLParser
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
class Tags(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))
class InlineImageTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory(prefix='hugo-inline-image-');cls.site=Path(cls.tmp.name)/'site';cls.site.mkdir()
  for name in ('content','layouts','static','data','assets'):shutil.copytree(ROOT/name,cls.site/name)
  shutil.copy2(ROOT/'hugo.toml',cls.site/'hugo.toml');cls.article=cls.site/'content/blog/qa-image';cls.article.mkdir()
  (cls.article/'cover.png').write_bytes(PNG);(cls.article/'image.png').write_bytes(PNG)
  with wave.open(str(cls.article/'sound.wav'),'wb') as f:f.setparams((1,2,8000,8000,'NONE','not compressed'));f.writeframes(bytes(16000))
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def build(self,shortcode):
  text='---\ntitle: "Recette synthétique"\nslug: qa-image\ncategories: [outils]\ndate: "2020-01-01"\ndraft: false\nimage: "cover.png"\n---\n\n'+shortcode+'\n'
  (self.article/'index.md').write_text(text,encoding='utf-8');out=Path(self.tmp.name)/'public'
  if out.exists():shutil.rmtree(out)
  return subprocess.run(['hugo','--source',str(self.site),'--destination',str(out)],capture_output=True,text=True,timeout=90),out
 def test_image_and_audio_without_cover(self):
  p,out=self.build('{{< atelier-image src="image.png" alt="Description synthétique" caption="Légende &amp; test" >}}\n\n{{< atelier-audio src="sound.wav" title="Écoute synthétique" >}}')
  self.assertEqual(p.returncode,0,p.stdout+p.stderr);parser=Tags();parser.feed((out/'blog/qa-image/index.html').read_text())
  images=[x for tag,x in parser.tags if tag=='img' and x.get('class')=='atelier-image__image'];self.assertEqual(len(images),1);self.assertEqual(images[0]['alt'],'Description synthétique');self.assertTrue(images[0]['src'].endswith('/blog/qa-image/image.png'))
  self.assertEqual(len([x for tag,x in parser.tags if tag=='audio']),1);self.assertEqual((out/'blog/qa-image/image.png').read_bytes(),PNG)
  self.assertIn('Légende &amp;amp; test',(out/'blog/qa-image/index.html').read_text())
 def test_no_caption_is_allowed_and_special_text_is_escaped(self):
  p,out=self.build('{{< atelier-image src="image.png" alt="Test &lt;script&gt;" caption="" >}}');self.assertEqual(p.returncode,0,p.stdout+p.stderr)
  text=(out/'blog/qa-image/index.html').read_text();self.assertNotIn('<script>',text);self.assertNotIn('<figcaption>',text)
 def test_rejects_bad_src_missing_resource_or_alt(self):
  for src,alt in [('https://evil.invalid/x.png','Texte'),('../image.png','Texte'),('missing.png','Texte'),('image.svg','Texte'),('image.png','')]:
   with self.subTest(src=src,alt=alt):
    p,_=self.build(f'{{{{< atelier-image src="{src}" alt="{alt}" >}}}}');self.assertNotEqual(p.returncode,0)
if __name__=='__main__':unittest.main(verbosity=2)
