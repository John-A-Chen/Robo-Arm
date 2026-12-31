from motion import *
import base64,subprocess,sys,os
root=Path('web')
def data():
 geo={}
 for n in 'LittlePlateL LittlePlateR LittleLinkPIP PivotPlateL PivotPlateR Palm Clamp Carrier ThumbPad IndexPad palm thumb wrist Housing Lid Eye PlateL PlateR MidL MidR LinkPIP LinkDIP Tip Spacer'.split():
  v=model(n,1)[2];ix=model(n,1)[3]
  pack=lambda a:base64.b64encode(a.tobytes()).decode()
  geo[n]=[pack(v.astype('<f4')),pack(ix.astype('<u4'))]
 rows=[]
 for s in S[:651]:
  rows.append(np.array([s['a1'],s['a2'],s['a3'],*s['P'],*s['Q'],*s['C'],s['lp'],s['ld'],s['act'],s['stroke']]).round(8).tolist())
 read=lambda f:json.load(open('results/'+f+'.json'))
 return dict(flats=read("flats"),geo=geo,state=rows,poses=read('poses'),design=read('geometry'),V3=read('v3_refined'),V4=read('v4_refined'),detail=read('v4_detail'),coarse=read('v4_coarse'))
if __name__=='__main__':
 node=Path(os.environ.get('NODE_PATH','web/node_modules'))
 exe=node/'.bin'/('esbuild.cmd' if os.name=='nt' else 'esbuild')
 snippet=subprocess.check_output([str(exe.resolve()),'web/main.js','--bundle','--minify','--legal-comments=none']).decode()
 lic='\n'.join((node/d/'LICENSE').read_text(encoding='utf8') for d in ['three','three-mesh-bvh'])
 page=(root/'page.html').read_text(encoding='utf8').replace('PAYLOAD',json.dumps(data(),separators=(',',':'))).replace('BUNDLE',snippet.replace('</script','<\\/script')).replace('LICENCE_TEXT',lic)
 Path('Hand-calculator.html').write_text(page,encoding='utf8')
