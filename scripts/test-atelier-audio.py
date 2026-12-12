"""Recette du shortcode audio dans une copie jetable du site, sans réseau."""
import base64
import math
import shutil
import struct
import subprocess
import tempfile
import unittest
import wave
from html.parser import HTMLParser
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')

class Tags(HTMLParser):
 def __init__(self): super().__init__();self.tags=[]
 def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))

class AudioBuildTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory(prefix='hugo-audio-');cls.site=Path(cls.tmp.name)/'site';cls.site.mkdir()
  for name in ('content','layouts','static','data','assets'):shutil.copytree(ROOT/name,cls.site/name)
  shutil.copy2(ROOT/'hugo.toml',cls.site/'hugo.toml')
  cls.article=cls.site/'content/blog/qa-audio';cls.article.mkdir()
  (cls.article/'cover.png').write_bytes(PNG)
  with wave.open(str(cls.article/'sound.wav'),'wb') as f:
   f.setnchannels(1);f.setsampwidth(2);f.setframerate(8000)
   f.writeframes(b''.join(struct.pack('<h',int(2000*math.sin(2*math.pi*440*i/8000))) for i in range(8000)))
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def run_build(self, shortcode):
  text='---\ntitle: "Audio recette"\nslug: qa-audio\ncategories: [outils]\ndate: "2020-01-01"\ndraft: false\nimage: "cover.png"\n---\n\n'+shortcode+'\n'
  (self.article/'index.md').write_text(text,encoding='utf-8')
  out=Path(self.tmp.name)/'public'
  if out.exists():shutil.rmtree(out)
  return subprocess.run(['hugo','--source',str(self.site),'--destination',str(out)],capture_output=True,text=True,timeout=60),out
 def test_valid_audio_and_accessibility(self):
  p,out=self.run_build('{{< atelier-audio src="sound.wav" cover="cover.png" alt="Pochette &amp; test" title="Entretien &amp; test" >}}')
  self.assertEqual(p.returncode,0,p.stdout+p.stderr)
  parser=Tags();parser.feed((out/'blog/qa-audio/index.html').read_text())
  audio=[a for tag,a in parser.tags if tag=='audio'];self.assertEqual(len(audio),1)
  self.assertIn('controls',audio[0]);self.assertNotIn('autoplay',audio[0]);self.assertEqual(audio[0].get('preload'),'none')
  self.assertEqual(audio[0].get('aria-label'),'Entretien &amp; test');self.assertTrue(audio[0]['src'].endswith('/blog/qa-audio/sound.wav'))
  images=[a for tag,a in parser.tags if tag=='img' and a.get('class')=='atelier-audio__cover'];self.assertEqual(len(images),1);self.assertEqual(images[0]['alt'],'Pochette &amp; test')
  self.assertTrue((out/'blog/qa-audio/sound.wav').is_file());self.assertTrue((out/'blog/qa-audio/cover.png').is_file())
 def test_audio_without_cover_is_playable(self):
  p,out=self.run_build('{{< atelier-audio src="sound.wav" title="Entretien" >}}')
  self.assertEqual(p.returncode,0,p.stdout+p.stderr)
  parser=Tags();parser.feed((out/'blog/qa-audio/index.html').read_text())
  audio=[a for tag,a in parser.tags if tag=='audio'];self.assertEqual(len(audio),1)
  self.assertEqual(audio[0]['aria-label'],'Entretien');self.assertIn('controls',audio[0])
  self.assertEqual([a for tag,a in parser.tags if tag=='img' and a.get('class')=='atelier-audio__cover'],[])
 def test_cover_without_description(self):
  p,out=self.run_build('{{< atelier-audio src="sound.wav" cover="cover.png" title="Entretien" >}}')
  self.assertEqual(p.returncode,0,p.stdout+p.stderr)
  parser=Tags();parser.feed((out/'blog/qa-audio/index.html').read_text())
  images=[a for tag,a in parser.tags if tag=='img' and a.get('class')=='atelier-audio__cover']
  self.assertEqual(len(images),1);self.assertEqual(images[0]['alt'],'')
 def test_rejects_external_url_and_missing_files(self):
  for src,cover,title in [('https://evil.invalid/x.wav','cover.png','Test'),('../sound.wav','cover.png','Test'),('missing.wav','cover.png','Test'),('sound.wav','missing.png','Test'),('sound.wav','cover.png','')]:
   with self.subTest(src=src,cover=cover,title=title):
    p,_=self.run_build(f'{{{{< atelier-audio src="{src}" cover="{cover}" alt="Description" title="{title}" >}}}}')
    self.assertNotEqual(p.returncode,0,'Le shortcode invalide doit échouer sans publication')
 def test_multiple_audio_renders_and_style_once(self):
  shortcode='{{< atelier-audio src="sound.wav" cover="cover.png" alt="Pochette" title="Entretien" >}}'
  p,out=self.run_build(shortcode+'\n\n'+shortcode)
  self.assertEqual(p.returncode,0,p.stdout+p.stderr)
  html=(out/'blog/qa-audio/index.html').read_text()
  self.assertEqual(html.count('<audio '),2)
  self.assertEqual(html.count('.atelier-audio__cover {'),1)

if __name__=='__main__':unittest.main(verbosity=2)
