import requests,json,os,sys,concurrent.futures as cf,pathlib
h={'User-Agent':'Moonshot, local 3D creative project'}
def get(t):
 fn,url=t
 data=requests.get(url,headers=h,timeout=45); data.raise_for_status()
 pathlib.Path(fn).parent.mkdir(parents=True,exist_ok=True)
 open(fn,'wb').write(data.content)
 print(fn,len(data.content),flush=True)
for item in sys.argv[1:]:
 d=requests.get('https://api.polyhaven.com/files/'+item,headers=h).json()['gltf']['1k']['gltf']
 files=[('obj/'+item+'.gltf',d['url'])]+[('obj/'+n,i['url']) for n,i in d['include'].items()]
 with cf.ThreadPoolExecutor(max_workers=4) as executor:list(executor.map(get,files))
