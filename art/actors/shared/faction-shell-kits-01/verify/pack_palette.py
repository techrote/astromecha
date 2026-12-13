"""Rebatch opaque flat-colour shell parts; preserve vertex order, normals and joint hierarchy."""
import sys,struct,json,io,math
import numpy as np
from pathlib import Path
from PIL import Image

def work(src,dest):
 b=Path(src).read_bytes()
 assert b[:4]==b'glTF'
 length,=struct.unpack_from('<I',b,12)
 d=json.loads(b[20:20+length])
 raw=b[28+length:]
 oldviews=d['bufferViews']; oldacc=d['accessors']
 mats=d['materials']
 assert not any(k in d for k in ('animations','skins','images','cameras')), 'shell only; no transform or texture donors to drop'
 assert len({m.get('doubleSided',False) for m in mats})==1
 oviews=[];oacc=[];buf=bytearray()
 comp={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
 shp={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
 def read(i):
  a=oldacc[i]; z=oldviews[a['bufferView']]; typ=np.dtype(comp[a['componentType']]); n=a['count']; c=shp[a['type']]
  assert not a.get('normalized') and 'sparse' not in a and z.get('buffer',0)==0
  return np.ndarray((n,c),buffer=raw,offset=z.get('byteOffset',0)+a.get('byteOffset',0),
      dtype=typ,strides=(z.get('byteStride',c*typ.itemsize),typ.itemsize)).copy()
 def addview(blob,target=None):
  buf.extend(b'\0'*((-len(buf))%4))
  v={'buffer':0,'byteOffset':len(buf),'byteLength':len(blob)}
  if target:v['target']=target
  r=len(oviews);oviews.append(v);buf.extend(blob)
  return r
 def acc(array,typ,kind,target,bounds=False):
  v=addview(array.tobytes(),target)
  a={'bufferView':v,'componentType':typ,'count':len(array),'type':kind}
  if bounds:a.update(min=array.min(axis=0).tolist(),max=array.max(axis=0).tolist())
  i=len(oacc);oacc.append(a);return i
 def light(m):return m.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1)
 maximum=max(1,max(map(light,mats)))
 width=2**math.ceil(math.log2(max(2,len(mats))))
 def srgb(x):return 12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055
 quant=lambda x:round(min(max(x,0),1)*255)
 cols=[];rms=[];ems=[]
 for m in mats:
  p=m.get('pbrMetallicRoughness',{})
  c=p.get('baseColorFactor',[1,1,1,1]);assert c[3]==1 and m.get('alphaMode','OPAQUE')=='OPAQUE'
  assert not (set(m)-{'name','doubleSided','pbrMetallicRoughness','emissiveFactor','extensions','alphaMode'})
  assert not (set(p)-{'baseColorFactor','metallicFactor','roughnessFactor'})
  assert not (set(m.get('extensions',{}))-{'KHR_materials_emissive_strength'})
  cols.append([quant(srgb(x)) for x in c[:3]])
  rms.append([255,quant(p.get('roughnessFactor',1)),quant(p.get('metallicFactor',1))])
  ems.append([quant(srgb(x*light(m)/maximum)) for x in m.get('emissiveFactor',[0,0,0])])
 faces=0; pcount=0
 for m in d['meshes']:
  idx=[];off=0; pos=[];norm=[];uv=[]
  pcount+=len(m['primitives'])
  for p in m['primitives']:
   a=p['attributes']; assert set(a)=={'POSITION','NORMAL'} and p.get('mode',4)==4
   v=read(a['POSITION']);n=read(a['NORMAL']); i=read(p['indices']).reshape(-1)
   assert len(i)%3==0 and np.max(i)<len(v) and len(n)==len(v)
   idx.append(i.astype('<u4')+off);pos.append(v);norm.append(n)
   uv.append(np.tile(np.array([(p['material']+.5)/width,.5],dtype='<f4'),(len(v),1)));off+=len(v);faces+=len(i)//3
  itype,enum=('<u2',5123) if off<=65536 else ('<u4',5125)
  m['primitives']=[{'attributes':{'POSITION':acc(np.concatenate(pos),5126,'VEC3',34962,True),'NORMAL':acc(np.concatenate(norm),5126,'VEC3',34962),'TEXCOORD_0':acc(np.concatenate(uv),5126,'VEC2',34962)},'indices':acc(np.concatenate(idx).astype(itype),enum,'SCALAR',34963),'material':0}]
 def texture(vals,name):
  im=Image.new('RGB',(width,1));im.putdata([tuple(x) for x in vals+[vals[-1]]*(width-len(vals))])
  f=io.BytesIO();im.save(f,format='PNG')
  return {'bufferView':addview(f.getvalue()),'mimeType':'image/png','name':name}
 d['images']=[texture(cols,'Base'),texture(rms,'Metal_Rough'),texture(ems,'Emission')]
 d['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
 d['textures']=[{'sampler':0,'source':i} for i in range(3)]
 d['materials']=[{'name':'Shell_Palette_PBR','doubleSided':mats[0].get('doubleSided',False),'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':1}},'emissiveFactor':[1,1,1],'emissiveTexture':{'index':2},'extensions':{'KHR_materials_emissive_strength':{'emissiveStrength':maximum}}}]
 d['extensionsUsed']=['KHR_materials_emissive_strength'];d['bufferViews']=oviews;d['accessors']=oacc
 buf.extend(b'\0'*((-len(buf))%4))
 d['buffers']=[{'byteLength':len(buf)}]
 j=json.dumps(d,separators=(',',':'),ensure_ascii=True).encode();j+=b' '*((-len(j))%4)
 Path(dest).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
 print(json.dumps({'input':Path(src).name,'triangles_preserved':faces,'material_surfaces_input':pcount,'material_surfaces_output':len(d['meshes']),'atlas_width':width}))
if __name__=='__main__':work(*sys.argv[1:])
