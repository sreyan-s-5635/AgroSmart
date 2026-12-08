"""Downloads PlantVillage (38 classes, real leaf photos) from GitHub into ./dataset.
Usage: python download_plantvillage.py [images_per_class]   (default 300; use 99999 for the full 54k-image set)"""
import os, sys, random, subprocess, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
random.seed(1); N=int(sys.argv[1]) if len(sys.argv)>1 else 300
if not os.path.exists("pv"): subprocess.run(["git","clone","--depth","1","--filter=blob:none","--no-checkout","https://github.com/spMohanty/PlantVillage-Dataset.git","pv"],check=True)
files=subprocess.run(["git","-C","pv","ls-tree","-r","--name-only","HEAD","raw/color"],capture_output=True,text=True,check=True).stdout.splitlines()
by=defaultdict(list)
for l in files: by[l.split("/")[2]].append(l)
jobs=[(c,f) for c,fs in by.items() for f in random.sample(fs,min(N,len(fs)))]
base="https://raw.githubusercontent.com/spMohanty/PlantVillage-Dataset/master/"
def get(j):
    c,f=j; d="dataset/"+c; os.makedirs(d,exist_ok=True); out=os.path.join(d,os.path.basename(f))
    if os.path.exists(out) and os.path.getsize(out)>1000: return 1
    for _ in range(3):
        try: open(out,"wb").write(urllib.request.urlopen(base+urllib.parse.quote(f),timeout=20).read()); return 1
        except Exception: pass
    return 0
with ThreadPoolExecutor(16) as ex: r=list(ex.map(get,jobs))
print("downloaded",sum(r),"of",len(jobs),"images into ./dataset")
