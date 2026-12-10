"""يحوّل خطوط صفحات المصحف (p*.ttf) إلى woff2 لتصغير حجم الموقع (٢٠٠ م.ب ← نحو ١١٦).
python3 scripts/fonts_woff2.py <مجلد ttf> <مجلد الناتج>
"""
import sys, os, glob
from multiprocessing import Pool
from fontTools.ttLib import TTFont
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
def conv(f):
    t = TTFont(f); t.flavor = 'woff2'
    t.save(os.path.join(out, os.path.basename(f)[:-4] + '.woff2'))
if __name__ == '__main__':
    files = sorted(glob.glob(os.path.join(src, 'p*.ttf')))
    with Pool() as p: p.map(conv, files, chunksize=8)
    print(len(files), 'خطًّا')
