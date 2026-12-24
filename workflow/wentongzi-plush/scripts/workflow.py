"""问童子毛绒工作流 v1.1.0. Independent recorded decisions -> proof -> release."""
import argparse, hashlib, json, math, os, re, shutil, subprocess, sys
from pathlib import Path
from xml.etree import ElementTree
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
TOOLS = Path(os.environ['WENTONGZI_TOOLS'])
BLENDER = Path(os.environ['WENTONGZI_BLENDER'])
if not TOOLS.is_absolute() or not BLENDER.is_absolute():
    raise ValueError('工具目录和程序须使用绝对路径')
PLUGIN = TOOLS / 'blender-addon'
OP = TOOLS / 'openplush' / 'bin' / 'openplush-cli.exe'
LIB = TOOLS / 'python-libs'
AUDIT = HERE.parents[2] / 'skill' / 'ovm-review-tech' / 'scripts' / 'check_pattern_mesh.py'
def check(ok,msg):
    if not ok: raise ValueError(msg)
def digest(p):
    with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def fetch(p):
    check(p.is_file() and not p.is_symlink(),f'缺少文件或链接不可用 {p}')
    return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,v):
    with p.open('x',encoding='utf-8') as f:
        json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
def check_brief(p):
    f=p/'brief.json'; b=fetch(f)
    for k in ('title','id','revision','purpose','form','material','assembly','test'):
        check(isinstance(b.get(k),str) and b[k].strip(),f'缺设计条目 {k}')
    check(b.get('units')=='mm','使用毫米并按实物尺寸填写')
    for key in ('size_mm','height_mm','depth_mm','opening_mm'):
        check(0 < float(b[key]) <= float(b['size_mm']),f'尺寸无效 {key}')
    fabric=b['fabric']
    check(fabric.get('category') in ('woven','knit','pile','felt') and float(fabric['defaultAllowanceMm'])>0,'面料或缝份缺失')
    check(fabric.get('id') and fabric.get('name'),'面料编号和名称必填')
    if fabric['category']=='pile':check(fabric.get('nap') is True,'绒面须注明毛向')
    check(str(fabric["name"]).isascii() and str(fabric["id"]).isascii(),'面料名、id 使用英文以兼容 OpenPlush')
    return b,digest(f)
def votes(p,b,stage,sha):
    reviewers=[]
    for role in ('design','pattern'):
        x=fetch(p/f'{stage}.{role}.json')
        check(x.get('revision')==b['revision'] and x.get('sha256')==sha,f'{role} 审核对象已变动，请重新审查')
        check(x.get('stage')==stage and x.get('role')==role,'审查阶段或分工不符')
        check(x.get('verdict')=='pass' and x.get('blockers')==[], f"{role} 未通过 {x.get('blockers')}")
        for field in ('reviewer','reason','test'):
            check(isinstance(x.get(field),str) and x[field].strip(),f'缺少 {role} 的 {field}')
        reviewers.append(x['reviewer'].strip().lower())
    check(len(set(reviewers))==2,'必须由两位不同的独立审查员出具意见')
    return reviewers
def approved(p):
    b,h=check_brief(p)
    votes(p,b,'design',h)
    return b,h
def manifest(folder):
    check(folder.is_dir() and not folder.is_junction() and not folder.is_symlink(),'缺少独立校样目录')
    items={}
    for f in sorted(folder.rglob('*')):
        check(not f.is_symlink() and not f.is_junction(),'校样目录不可链接外部文件')
        if f.is_file():items[f.relative_to(folder).as_posix()]=digest(f)
    return items
def run(cmd,cwd,env,log,timeout=240):
    r=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env,timeout=timeout,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    msg=r.stdout.decode('utf-8','replace')
    log.write_text(msg,encoding='utf8')
    if r.returncode:raise ValueError(f'{log.name} 失败 {r.returncode} {msg[-900:]}')
def dimensions_pdf(path):
    sys.path.insert(0,str(LIB))
    from pypdf import PdfReader
    doc=PdfReader(path)
    check(len(doc.pages)>0,'空 PDF')
    for page in doc.pages:
        box=page.mediabox
        sides=sorted([float(box.width)*25.4/72,float(box.height)*25.4/72])
        check(abs(sides[0]-210)<0.6 and abs(sides[1]-297)<0.6,'页面并非 A4')
    return len(doc.pages)
def validate_raw(q,b):
    raw=q/'pattern'
    r=fetch(raw/'pattern.json')
    svg=ElementTree.parse(raw/'pattern.svg').getroot()
    check(all(svg.get(k,'').endswith('mm') for k in ['width','height']),'SVG 缺毫米单位')
    pages=dimensions_pdf(raw/'pattern.pdf')
    count=0; pieces=[]
    sys.path.insert(0,str(LIB))
    from shapely.geometry import Polygon
    for t in r['pieces']:
        n=sum(t['cuts'].values())
        check(n>0,'裁片数不合理')
        sew=Polygon(t['sewing_line_mm']);cut=Polygon(t['cut_line_mm'])
        check(sew.is_valid and cut.is_valid and sew.area>0 and cut.area>sew.area and cut.buffer(.01).contains(sew),'裁片外轮廓自交或未包住缝线')
        pieces.append({'id':t['piece'],'cuts':t['cuts'],'sew_mm':round(sew.length,2),'cut_mm':round(cut.length,2),'spacing_mm':round(cut.exterior.distance(sew.exterior),3),'distortion':t['distortion']})
        count+=n
    check(count>0,'没有可用裁片')
    audit=fetch(q/'mesh-audit.json')
    check(audit['status'] in ('pass','degraded'),'网格检查失败，退回修版')
    meta=fetch(q/'mesh-info.json')
    check(meta['panels']==count,'UV 分片数与实际裁片数不符')
    check(all(abs(e['spacing_mm']-b['fabric']['defaultAllowanceMm'])<.15 for e in pieces),'净线和裁线间距与指定缝份不符')
    return {'a4_pages':pages,'svg_mm':[svg.get('width'),svg.get('height')],'cuts':count,'pieces':pieces,'warnings':r['warnings'],'mesh':meta,'audit':audit['status'],'degraded':[x['degraded_reasons'] for x in audit['objects']]}
def draft(p,model,name):
    b,h=approved(p)
    model=model.resolve()
    check(model.is_file() and model.suffix.lower()=='.blend','选择已有的 .blend 文件')
    check(BLENDER.is_file() and OP.is_file() and AUDIT.is_file(),'本机缺少 Blender、OpenPlush 或 OVM 检查器')
    check(name and not name.startswith('-'),'指定带 Mark Seam 的实体名称')
    check(model.parent==p,'请在项目版本目录内使用 .blend 独立交付工程')
    origin=digest(model)
    q=p/'proof'
    check(not q.exists(),'已有校样。保留原版，新建下一个版本的项目目录')
    q.mkdir()
    write(q/'fabric.json',b['fabric'])
    with TemporaryDirectory(dir=TOOLS,prefix='test-') as tmp:
        env=os.environ.copy()
        env.update(TEMP=tmp,TMP=tmp,TMPDIR=tmp,PYTHONDONTWRITEBYTECODE='1',BLENDER_USER_RESOURCES=tmp,BLENDER_USER_CONFIG=tmp,BLENDER_USER_SCRIPTS=tmp,BLENDER_USER_EXTENSIONS=tmp)
        run([BLENDER,'--background','--factory-startup','--offline-mode','--disable-autoexec',model,'--python-exit-code','7','--python',HERE/'bridge.py','--',name,q,PLUGIN,AUDIT,str(b['size_mm'])],p,env,p/'blender.log')
        check(digest(model)==origin,'源文件已变化')
        run([OP,'pattern',q/'model.obj','--seams',q/'seams.json','--fabric',q/'fabric.json','--size-mm',str(b['size_mm']),'--page','a4','-o',q/'pattern'],p,env,p/'openplush.log')
    report=validate_raw(q,b)
    report.update(design_sha256=h,model_sha256=origin,object=name)
    write(q/'check.json',report)
    print(json.dumps(report,ensure_ascii=False)[:2000])

def paired_proof(q,reg,pages):
    # Custom paired-template sheets carry a page transform, not a marks file.
    from pypdf import PdfReader
    check(isinstance(reg.get('pages'),list) and len(reg['pages'])==pages,'未识别的对位记录')
    pattern=fetch(q/'pattern'/'pattern.json')
    for page,record in zip(PdfReader(q/'sewing-guide.pdf').pages,reg['pages'],strict=True):
        vectors=[]; line=[]; scale=25.4/72
        for args,op in page.get_contents().operations:
            if op==b'cm':
                check(float(args[1])==0 and float(args[2])==0,'不支持的图纸变换')
                scale*=float(args[0])
                check(float(args[0])==float(args[3]),'非等比输出')
            if op==b'm':
                line=[]; vectors.append(line)
            if op in (b'm',b'l'):line.append([float(v)*scale for v in args])
        paths=[a for a in vectors if len(a)>3]
        check(len(paths)>=3,'无法复核裁线、净缝线和返口')
        cut,seam,gap=paths[:3]
        def size(seq):return sum(math.dist(v,w) for v,w in zip(seq,seq[1:]))
        check(abs(size(gap)-reg['opening_mm'])<.01 and abs(size(gap)+size(seam)-reg['sewing_length_mm'])<.01,'纸面返口或净线与对位记录不符')
        a,b=record['native_to_page_affine_mm']
        ref=next(x for x in pattern['pieces'] if x['piece']==record['source_piece'])
        xy=[(a[0]*x+a[1]*y+a[2],b[0]*x+b[1]*y+b[2]) for x,y in ref['cut_line_mm']]
        check(len(cut)==len(xy) and max(math.dist(u,v) for u,v in zip(cut,xy))<.01,'裁线与原纸样位置不匹配')
def checkpoint(p,b,h):
    q=p/'proof'
    r=fetch(q/'check.json')
    check(r.get("design_sha256")==h,'设计已变，重新打版')
    recheck=validate_raw(q,b)
    check(all(r.get(k)==v for k,v in recheck.items()),'几何或质检报告变更，请重新生成')
    check((q/'sewing-guide.pdf').is_file() and (q/'registration.json').is_file(),'请先补足等比例标注版 sewing-guide.pdf 与对位记录 registration.json')
    total_pages=dimensions_pdf(q/'sewing-guide.pdf')
    reg=fetch(q/'registration.json')
    check(reg and isinstance(reg,dict),'对位记录不能为空')
    check(reg.get('verified') is True,'标注或核尺未通过，退回开版师')
    check(reg.get('pattern_sha256',reg.get('source_sha256'))==digest(q/'pattern'/'pattern.json'),'标注来源不匹配')
    if 'pattern_sha256' in reg:
        check(reg.get('pdf_sha256')==digest(q/'sewing-guide.pdf'),'标注版 PDF 发生变化')
        check((p/'marks.json').is_file() and digest(p/'marks.json')==reg.get('marks_sha256'),'标注点未复核或已变更')
        check(reg.get('cuts')==r['cuts'] and reg.get('pages')==len(reg.get('page_details',[])),'裁片或页数有误')
        lookup={}
        for row in reg['page_details']:
            key=row['piece']; gap=float(row['opening_mm'])
            check(abs(lookup.setdefault(key,gap)-gap)<.01,'同一模板的镜像或分页返口不一致')
        check(set(lookup)=={piece['id'] for piece in r['pieces']},'裁片标记不全')
        openings=[v for v in lookup.values() if v>0]
        check(any(abs(t-b['opening_mm'])<=.1 for t in openings),'主返口长度与简报不符')
        check(reg.get('check_square_mm')==30 and reg.get('max_pdf_error_mm',1)<.01,'未通过出图核尺')
    else:
        check('opening_mm' in reg and 'allowance_mm' in reg and reg.get('scale')==1,'缺少标注版的返口、缝份或原尺寸声明')
        paired_proof(q,reg,total_pages)
    if reg.get('revision'):check(reg['revision']==b['revision'],'对位记录版本不符')
    if isinstance(reg.get('pages'),int):check(total_pages==reg['pages'],'图纸页数不一致')
    if 'opening_mm' in reg:check(abs(reg['opening_mm']-b['opening_mm'])<.1,'返口长度不一致')
    if 'allowance_mm' in reg:check(abs(reg['allowance_mm']-b['fabric']['defaultAllowanceMm'])<.1,'缝份不同')
    check(any(not f.is_symlink() and digest(f)==r['model_sha256'] for f in p.glob('*.blend')),'当前版本内没有与纸样一致的原模型')
    check(fetch(q/'fabric.json')==b['fabric'],'面料与设计不符')
    files=manifest(q)
    check(all(f in files for f in ['front.png','side.png','back.png']),'请补正侧背三视图供审查')
    check(all(f in files for f in ('model.obj','seams.json','fabric.json','pattern/pattern.pdf','pattern/pattern.svg','pattern/pattern.json','mesh-audit.json','mesh-info.json','check.json')),'校样不完整')
    ticket={'brief':h,'markers':digest(p/'marks.json') if (p/'marks.json').is_file() else None,'decision_hashes':[digest(p/f'design.{role}.json') for role in ['design','pattern']],'artifacts':files}
    return ticket,hashlib.sha256(json.dumps(ticket,sort_keys=True).encode('utf8')).hexdigest()
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('command',choices=['hash','gate','draft','proof','release','verify'])
    cli.add_argument('project',type=Path)
    cli.add_argument('--blend',type=Path)
    cli.add_argument('--object')
    opts=cli.parse_args()
    p=opts.project.resolve()
    check(p.is_dir() and p.parent != p,'请指定独立的项目版本目录')
    if opts.command=='hash':
        print(check_brief(p)[1]);return
    b,h=approved(p)
    if opts.command=='gate':
        print('DESIGN PASS',b['revision'],h);return
    if opts.command=='draft':
        check(opts.blend and opts.object,'请指定 --blend 与 --object')
        draft(p,opts.blend,opts.object);return
    ticket,token=checkpoint(p,b,h)
    if opts.command=='proof':
        print('PROOF FOR REVIEW',token);return
    votes(p,b,'proof',token)
    final=p/'release'
    if opts.command=='release':
        check(not final.exists(),'禁止覆盖已放行的纸样，请使用新版本')
        target=p/'checking-release'
        check(not target.exists(),'检查待核对子目录后再操作')
        shutil.copytree(p/'proof',target)
        check(manifest(target)==ticket['artifacts'],'复制结果有变化')
        check(approved(p)==(b,h) and checkpoint(p,b,h)[1]==token,'文件有变化')
        votes(p,b,'proof',token)
        target.rename(final)
    check(manifest(final)==ticket['artifacts'],'交付件与复核件不符')
    print('TRIAL ONLY',token,final/'sewing-guide.pdf')
if __name__=='__main__':
    try: main()
    except Exception as error:
        print('STOP',error,file=sys.stderr);sys.exit(1)
