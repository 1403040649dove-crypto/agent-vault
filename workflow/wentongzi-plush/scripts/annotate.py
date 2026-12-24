"""毛绒纸样标注 v1.0.0。先运行 python -B annotate.py 项目目录 --inspect。

将 proof/marks.template.json 另存为项目根目录下的 marks.json，再填写各片。
nap 为毛向起终点，opening 为沿序号递增方向的返口两端，无返口用 null。
notches 以对位代号为键、点号为值。所有点号从零起，可用小数表示边内比例。
例如 {"pieces":{"0":{"name":"主体","nap":[45,5],"opening":[1,9.5],
"notches":{"A":23,"B":66}}}}。保留模板中的源文件校验值可检测重新展平。
"""
import argparse
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import sys

LIB = Path(os.environ['WENTONGZI_TOOLS']) / 'python-libs'
if not LIB.is_absolute():
    raise ValueError('工具目录须使用绝对路径')
sys.path.insert(0, str(LIB))
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen.canvas import Canvas
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

INK, TEAL, RUST, PALE = "#172D3B", "#006B67", "#B73F18", "#9EB4B5"
FONT = "STSong-Light"
W, H, LAP = 184, 214, 16
X, Y = 13, 49


def require(cond, message):
    if not cond:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "JSON 出现重复键，请检查纸样编号或对位代号")
    return result


def read(path):
    require(path.is_file() and not path.is_symlink(), f"找不到有效文件 {path}")
    data = path.read_bytes()
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique), digest(data)


def encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False).encode()


def save(path, data):
    if path.exists():
        require(path.is_file() and not path.is_symlink() and path.read_bytes() == data,
                f"保留已有文件 {path.name}，请在新版本目录内制作修订稿")
    else:
        with path.open("xb") as stream:
            stream.write(data)


def contour(raw, key):
    pts = raw[key]
    require(isinstance(pts, list) and len(pts) >= 3 and all(
        len(p) == 2 and all(type(v) in (int, float) and math.isfinite(v) for v in p)
        for p in pts), f"{key} 须为二维毫米坐标")
    if pts[-1] == pts[0]:
        pts = pts[:-1]
    require(len(pts) >= 3 and all(p != pts[i-1] for i, p in enumerate(pts)),
            f"{key} 含零长度边")
    return pts


def validate(raw):
    s, c = (contour(raw, k) for k in ("sewing_line_mm", "cut_line_mm"))
    a, b = Polygon(s), Polygon(c)
    require(a.is_valid and b.is_valid and b.contains(a) and a.exterior.disjoint(b.exterior),
            "净线、裁线必须无自交，且裁线须完整包围净线")
    cuts = raw["cuts"]
    require(set(cuts) == {"as_printed", "flipped"} and
            all(type(n) is int and n >= 0 for n in cuts.values()) and sum(cuts.values()) > 0,
            "cuts 应含非负整数 as_printed 和 flipped，合计大于零")
    return s, c


def parse_marks(m, s, c):
    n = len(s)

    def point(t):
        require(type(t) in (int, float) and 0 <= t < n,
                f"点号 {t!r} 无效，应为 0 至 {n-1} 的序号或边内插值")
        i = int(t)
        return tuple(a + (b-a)*(t-i) for a, b in zip(s[i], s[(i+1) % n]))

    def pair(field):
        p = m[field]
        require(isinstance(p, list) and len(p) == 2, f"{field} 请填写两个不同点号")
        a, b = map(point, p)
        require(math.dist(a, b) > 0.01, f"{field} 两点重合")
        return a, b

    require(isinstance(m["name"], str) and m["name"].strip() and
            m["name"].isprintable() and len(m["name"]) <= 18, "请填写 1 至 18 字的裁片名称")
    a, b = pair("nap")
    nap = ((b[0]-a[0])/math.dist(a,b), (b[1]-a[1])/math.dist(a,b))
    opening = []
    if m["opening"] is not None:
        a, b = pair("opening")
        start, end = m["opening"]
        if end < start:
            end += n
        opening = [a] + [s[i % n] for i in range(int(start)+1, math.ceil(end))] + [b]
    edge = Polygon(c).exterior
    notches = {}
    require(isinstance(m["notches"], dict), "请填写 notches 对位代号与点号，无对位写 {}")
    for k, t in m["notches"].items():
        require(re.fullmatch(r"[A-Za-z0-9]{1,3}", k), "对位代号限 1 至 3 个字母或数字")
        p = point(t)
        q = nearest_points(Point(p), edge)[1].coords[0]
        require(all(math.dist(q, x["cut"]) >= 1 for x in notches.values()),
                f"对位点 {k} 与其他裁边记号重合或间距不足 1 mm")
        notches[k] = dict(seam=p, cut=q)
    return nap, opening, notches


def text(pdf, x, y, msg, size=10, color=INK, font=FONT, align="left"):
    pdf.setFillColor(color)
    pdf.setFont(font, size)
    fn = {"left": pdf.drawString, "center": pdf.drawCentredString, "right": pdf.drawRightString}[align]
    fn(x*mm, y*mm, str(msg))


def path(pdf, points, color=INK, width=.28, closed=False, dash=()):
    pdf.setStrokeColor(color)
    pdf.setLineWidth(width*mm)
    pdf.setDash([x*mm for x in dash])
    obj = pdf.beginPath()
    obj.moveTo(*(v*mm for v in points[0]))
    for p in points[1:]:
        obj.lineTo(*(v*mm for v in p))
    if closed:
        obj.close()
    pdf.drawPath(obj)


def dot(pdf, p, size, color):
    pdf.setFillColor(color)
    pdf.circle(p[0]*mm, p[1]*mm, size*mm, stroke=0, fill=1)


def arrow(pdf, center, vector, length):
    x, y = center
    u, v = vector
    def tip(a, b):
        return x+a*u-b*v, y+a*v+b*u
    h = length/2
    path(pdf, [tip(-h,0),tip(h,0)], TEAL, .5)
    path(pdf, [tip(h-2,1.2),tip(h,0),tip(h-2,-1.2)], TEAL, .5)


def labels(pdf, values, inspect, cut, sew):
    # Leader positions are independent of the original control points.
    used = []
    cut_edge = Polygon(cut).exterior
    sew_edge = Polygon(sew).exterior
    for name, a, b in values:
        theta = math.atan2(b[1]-a[1], b[0]-a[0])
        w = .8 + len(str(name)) * (.72 if inspect else .95)
        h = 1.6 if inspect else 2
        for distance in (4, 7, 10, 13, 16, 20, 24, 30, 36):
            for turn in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6):
                angle = theta + turn*math.pi/6
                x, y = b[0]+distance*math.cos(angle), b[1]+distance*math.sin(angle)
                if not (X+w < x < X+W-w and Y+h < y < Y+H-h):
                    continue
                label = Point(x,y)
                if min(cut_edge.distance(label),sew_edge.distance(label)) < max(w,h):
                    continue
                if all(abs(x-i) >= w+j or abs(y-k) >= 2*h for i,k,j in used):
                    break
            else:
                continue
            break
        else:
            raise ValueError("点号过密，请简化轮廓或减少相邻的对位标记")
        used.append((x,y,w))
        path(pdf, [b,(x-2*math.cos(angle),y-2*math.sin(angle))], PALE, .14)
        text(pdf, x, y-.9, name, 7 if inspect else 9, TEAL, "Helvetica-Bold", "center")


def render_piece(pdf, raw, s, c, marks, records, vectors):
    pid, cuts = raw["piece"], raw["cuts"]
    inspect = marks is None
    if not inspect:
        nap, opening, notches = parse_marks(marks, s, c)
    left, bottom, right, top = Polygon(c).bounds
    width, height = right-left, top-bottom
    gap = 10
    scale = min((W-2*gap)/width,(H-2*gap)/height) if inspect else 1
    cols = 1 if inspect else max(1,math.ceil((width+2*gap-LAP)/(W-LAP)))
    rows = 1 if inspect else max(1,math.ceil((height+2*gap-LAP)/(H-LAP)))
    require(cols*rows <= 250, "单片超过 250 张 A4，请核实毫米单位或使用大幅面输出")
    for mirror, count in [(False,1)] if inspect else [(False,cuts["as_printed"]),(True,cuts["flipped"])]:
        if not count:
            continue
        sign = -1 if mirror else 1
        for row in range(rows):
            for col in range(cols):
                cx = X+W/2+((cols-1)/2-col)*(W-LAP)
                cy = Y+H/2+(row-(rows-1)/2)*(H-LAP)
                def xy(p):
                    return cx+sign*scale*(p[0]-(left+right)/2), cy+scale*(p[1]-(top+bottom)/2)
                sew, cut = list(map(xy,s)), list(map(xy,c))
                tag = "镜像" if mirror else "原向"
                text(pdf, X, 281, f"P{pid}   " + ("缝线点号索引" if inspect else marks["name"]), 16)
                text(pdf, X+W, 281, f"{len(records)+1:02d}   /   A4", 11, TEAL, "Helvetica-Bold", "right")
                detail = f"原向 {cuts['as_printed']} 片    镜像 {cuts['flipped']} 片"
                if inspect:
                    detail += f"      点号 0 - {len(s)-1}     示意图，勿用于裁剪"
                else:
                    detail = f"{tag}裁 {count} 片     本版合计  " + detail
                    detail += f"      第 {row+1}/{rows} 行    第 {col+1}/{cols} 列"
                text(pdf, X, 272, detail, 10, TEAL)
                pdf.setLineJoin(1)
                pdf.saveState()
                clip = pdf.beginPath()
                clip.rect(X*mm,Y*mm,W*mm,H*mm)
                pdf.clipPath(clip,stroke=0)
                path(pdf, cut, INK, .34, True)
                path(pdf, sew, INK, .22, True, (2,1.4))
                labels_here = []
                if inspect:
                    edge = Polygon(cut).exterior
                    for i, p in enumerate(sew):
                        q = nearest_points(Point(p),edge)[1].coords[0]
                        path(pdf,[p,q],PALE,.14)
                        dot(pdf, p, .48, TEAL)
                        labels_here.append((i,p,q))
                else:
                    if opening:
                        op = list(map(xy, opening))
                        path(pdf, op, RUST, .9, False, (.9, .75))
                        for p in (op[0],op[-1]):
                            dot(pdf,p,1.2,RUST)
                    for name, pair in notches.items():
                        a, b = xy(pair["seam"]), xy(pair["cut"])
                        path(pdf, [a,b], TEAL, .35)
                        dot(pdf,a,.6,TEAL)
                        dot(pdf,b,.8,TEAL)
                        if X <= b[0] <= X+W and Y <= b[1] <= Y+H:
                            labels_here.append((name,a,b))
                    direct = (sign*nap[0], nap[1])
                    area = Polygon(sew)
                    q = area.representative_point()
                    room = q.distance(area.exterior)
                    if room > 5:
                        arrow(pdf, q.coords[0], direct, min(22,room*1.5))
                labels(pdf,labels_here,inspect,cut,sew)
                pdf.restoreState()
                info = dict(page=len(records)+1,piece=pid,mirror=mirror,row=row+1,col=col+1,
                            rows=rows,cols=cols,scale=scale)
                if inspect:
                    text(pdf,X,37,"填写 marks.json 时按图中点号录入。小数表示相邻两点之间的位置。")
                    text(pdf,X,29,"毛向按起点指向终点。返口从起点沿递增方向走到终点，最后一点后回到 0。")
                    text(pdf,X,21,"镜像页自动翻转所有标记。多张同版纸样请按标注的数量裁剪。")
                else:
                    if rows*cols > 1:
                        path(pdf,[(X,Y),(X+W,Y),(X+W,Y+H),(X,Y+H)],PALE,.15,True)
                        for x in (X+LAP/2,X+W-LAP/2):
                            for y in (Y+LAP/2,Y+H-LAP/2):
                                path(pdf,[(x-2,y),(x+2,y)],INK,.2)
                                path(pdf,[(x,y-2),(x,y+2)],INK,.2)
                    pdf.setStrokeColor(INK)
                    pdf.setDash([])
                    pdf.setLineWidth(.22*mm)
                    pdf.rect(167*mm,12*mm,30*mm,30*mm)
                    text(pdf,182,26,"30 mm",10,INK,"Helvetica","center")
                    arrow(pdf,(20,36),direct,11)
                    text(pdf,29,35,"毛向      实线裁剪      长虚线缝合      字母或数字对位",10)
                    length = LineString(opening).length if opening else 0
                    text(pdf,X,26,f"两圆点间短虚线留返口  {length:.1f} mm" if opening else "本片无返口",10,RUST)
                    text(pdf,X,18,"按 100% 实际大小打印，关闭适应页面。量右侧方框，两边均为 30 mm。",9)
                    if cols*rows > 1:
                        text(pdf,X,11,f"按行列拼接，图框重叠 {LAP} mm，对齐相邻十字后再裁。整张拼好后按页首数量裁片。",8.5)
                    info.update(copies=count,nap_unit=direct,opening_mm=length,marks=marks,
                                source_notches_mm=notches,seam_mm=Polygon(s).length,cut_mm=Polygon(c).length,
                                origin_mm=xy((0,0)))
                records.append(info)
                vectors.append(([cut,sew],(c,s)))
                pdf.showPage()


def verify(data, vectors, inspect):
    pages = PdfReader(io.BytesIO(data)).pages
    require(len(pages) == len(vectors) > 0,"输出页数异常")
    error = 0
    for page, (expected,source) in zip(pages,vectors):
        require(math.dist((float(page.mediabox.width),float(page.mediabox.height)),A4) < .01,
                "输出尺寸非 A4")
        paths, boxes = [], []
        for args, op in page.get_contents().operations:
            if op == b"cm":
                require(list(map(float,args)) == [1,0,0,1,0,0],"检测到额外缩放或位移")
            elif op == b"re":
                boxes.append([float(v)/mm for v in args])
            elif op in (b"m",b"l"):
                if op == b"m":
                    paths.append([])
                paths[-1].append([float(v)/mm for v in args])
        if not inspect:
            require(any(math.dist(b,[167,12,30,30]) < .01 for b in boxes),"核尺框异常")
        for ref, actual, raw in zip(expected,paths[:2],source,strict=True):
            require(len(ref) == len(actual),"纸样顶点数变化")
            error = max(error,max(math.dist(a,b) for a,b in zip(ref,actual)))
            if not inspect:
                require(abs(Polygon(actual).length-Polygon(raw).length)<.01,
                        "PDF 实际曲线周长与原始毫米轮廓不符")
    require(error < .01, "PDF 坐标误差超过 0.01 mm")
    return error


def main():
    cli = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("project", type=Path)
    cli.add_argument("--inspect", action="store_true", help="导出缝线点号图及 marks.json 模板")
    args = cli.parse_args()
    root = args.project.resolve()
    out = root/"proof"
    require(root.parent != root and out.is_dir() and out.resolve()==out and
            (out/"pattern").resolve()==out/"pattern","请指定独立项目目录，proof 和 pattern 不可为链接")
    os.environ.update(TEMP=str(out),TMP=str(out),TMPDIR=str(out))
    pattern, source = read(out/"pattern"/"pattern.json")
    pieces = pattern["pieces"]
    ids = [str(p["piece"]) for p in pieces]
    require(ids and len(ids)==len(set(ids)) and all(re.fullmatch(r"\d{1,9}",i) for i in ids),
            "纸样编号缺失或重复")
    if args.inspect:
        template = dict(pattern_sha256=source,pieces={i:dict(name="",nap=[None,None],
                      opening=None,notches={}) for i in ids})
    else:
        require((root/"marks.json").is_file(),
                '请先运行 python -B annotate.py "项目目录" --inspect。'
                '把 proof/marks.template.json 另存为项目根目录的 marks.json，'
                '对照 proof/points.pdf 填写各片名称、毛向、返口和对位点。详见 --help。')
        config, marks_hash = read(root/"marks.json")
        require(config.get("pattern_sha256",source)==source,"原纸样已改变，请重新核对点号")
        require(set(config["pieces"])==set(ids) and all(isinstance(v,dict) for v in config["pieces"].values()),
                f"marks.json 需逐一包含纸样编号 {ids}")
    pdfmetrics.registerFont(UnicodeCIDFont(FONT))
    buffer = io.BytesIO()
    pdf = Canvas(buffer,pagesize=A4,invariant=1)
    pdf.setTitle("缝线点号索引" if args.inspect else "原尺寸毛绒纸样")
    pdf.setAuthor("")
    records, vectors = [], []
    for key, raw in zip(ids,pieces):
        try:
            s,c = validate(raw)
            render_piece(pdf,raw,s,c,None if args.inspect else config["pieces"][key],records,vectors)
        except (ValueError,TypeError,KeyError) as e:
            raise ValueError(f"P{key} 标注或轮廓有误 {e}") from e
    pdf.save()
    data = buffer.getvalue()
    error = verify(data,vectors,args.inspect)
    if args.inspect:
        save(out/"points.pdf",data)
        save(out/"marks.template.json",encode(template))
        print("请参照 proof/points.pdf 填写模板，另存为项目根目录 marks.json。")
    else:
        report = dict(verified=True,version="1.0.0",pages=len(records),page_details=records,
                      paper_mm=[210,297],scale=1,check_square_mm=30,overlap_mm=LAP,
                      max_pdf_error_mm=error,pattern_sha256=source,marks_sha256=marks_hash,
                      pdf_sha256=digest(data),cuts=sum(sum(p["cuts"].values()) for p in pieces),
                      verification="A4, calibration square and full-scale PDF outline vertices")
        save(out/"sewing-guide.pdf",data)
        save(out/"registration.json",encode(report))
        print(f"已核验 {len(records)} 页 A4 纸样，最大坐标误差 {error:.6f} mm")


if __name__=="__main__":
    try:
        main()
    except (ValueError,TypeError,KeyError,OSError) as exc:
        sys.exit(f"STOP {exc}")
