"""Sets Godot import options for our assets (headless import cannot auto-detect 3D use). Run after the first import, then import again."""
import glob, re
def fix(f, **kv):
    s = o = open(f, encoding='utf8').read()
    for k, v in kv.items(): s = re.sub(r'(?m)^' + re.escape(k.replace('__', '/')) + r'=.*$', k.replace('__', '/') + '=' + v, s)
    if s != o: open(f, 'w', encoding='utf8', newline='\n').write(s); return 1
    return 0
n = 0
for f in glob.glob('assets/textures/**/*.png.import', recursive=True):
    nm = '_normal' in f
    n += fix(f, compress__mode='2', compress__high_quality='true' if not nm else 'false', mipmaps__generate='true', compress__normal_map='1' if nm else '2', detect_3d__compress_to='0', roughness__mode='1' if '_orm' in f or nm else '0')
for f in glob.glob('assets/audio/**/*.ogg.import', recursive=True): n += fix(f, loop='true')
print('import settings changed:', n)
