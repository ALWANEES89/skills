"""Convert a PPTX or an edited storyboard into a local interactive show."""
import argparse, base64, hashlib, json, re, shutil, zipfile
from pathlib import Path
from urllib.request import urlopen

ASSETS = Path(__file__).resolve().parents[1] / "assets/immersive"
MODEL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
SHA = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"

def extract(file):
    from pptx import Presentation
    with zipfile.ZipFile(file) as z:
        if sum(x.file_size for x in z.infolist()) > 400_000_000:
            raise ValueError("Split this large deck before importing")
    slides = []
    def visit(shapes):
        for shape in shapes:
            if hasattr(shape, "shapes"):
                yield from visit(shape.shapes)
            else:
                yield shape
    for i, slide in enumerate(Presentation(file).slides, 1):
        title = slide.shapes.title
        name = title.text.strip() if title is not None else ""
        body, images, review = [], [], []
        for obj in visit(slide.shapes):
            if title is not None and title.shape_id == obj.shape_id:
                continue
            if obj.has_text_frame and obj.text.strip():
                body.append(obj.text.strip())
            if obj.has_table:
                body.extend(" | ".join(c.text for c in row.cells) for row in obj.table.rows)
            if obj.shape_type == 13:
                pic = obj.image
                if pic.ext in ("jpg","jpeg","png","webp"):
                    images.append((obj.width * obj.height, pic))
                else:
                    review.append("unsupported picture")
            elif not obj.has_text_frame and not obj.has_table:
                review.append(obj.name)
        if not name and body and len(body[0]) < 95:
            name = body.pop(0)
        image = ""
        if images:
            pic = max(images, key=lambda x:x[0])[1]
            image = "data:image/"+("jpeg" if pic.ext=="jpg" else pic.ext)+";base64,"+base64.b64encode(pic.blob).decode()
            review.append("Check uncropped background and any additional pictures")
        if not body and not name:
            review.append("No native text; verify visually")
        slides.append(dict(title=name or f"شريحة {i}", body="\n".join(body), image=image, review=review))
    return slides

def build(args):
    out = args.output
    if out.exists() and any(out.iterdir()):
        raise ValueError("Choose a new output directory")
    slides = extract(args.source) if args.source.suffix.lower()==".pptx" else json.loads(args.source.read_text(encoding="utf8"))
    if not slides:
        raise ValueError("Empty presentation")
    count = len(slides)
    starts = args.starts or list(range(2,min(5,count+1)))
    if starts and (starts[0]!=2 or starts!=sorted(set(starts)) or starts[-1]>count or len(starts)>6):
        raise ValueError("Use 1-6 increasing chapter starts beginning with 2")
    poll = 1 if len(starts)>1 else -1
    if args.pump_after and not 2<=args.pump_after<=count:
        raise ValueError("Place the lab after a content slide")
    pages, paths, bg, names = [], [], [], []
    lab = -1
    for i,s in enumerate(slides,1):
        img = s.get("image","")
        if img and not re.fullmatch(r"data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+",img):
            raise ValueError("Use local raster image data only")
        bg.append(img)
        if i==2 and poll==1:
            pages.append([0,"مجلس الجمهور","من أين نبدأ؟","اختاروا المسار الأول، ثم نستكشف بقية الموضوعات."])
        if i in starts:
            paths.append([])
            names.append(s["title"][:62])
        if paths:
            paths[-1].append(len(pages))
        pages.append([i-1,s.get("tag",f"المشهد {i}"),s["title"],s.get("body","")])
        if i==args.pump_after:
            lab = len(pages)
            paths[-1].append(lab)
            pages.append([i-1,"مختبر تعليمي","مضخّة الطرد المركزي","اسحب المجسّم لتدويره، أو استخدم شريط التفكيك."])
    assets = args.assets
    n = assets/"node_modules"
    html = (ASSETS/"player.html").read_text(encoding="utf8")
    vision = n/"@mediapipe/tasks-vision"
    def enc(p):
        return base64.b64encode(p.read_bytes()).decode()
    if args.hand:
        model = assets/"hand.task"
        data = model.read_bytes() if model.exists() else urlopen(MODEL,timeout=60).read()
        if hashlib.sha256(data).hexdigest()!=SHA:
            raise ValueError("Unexpected hand model checksum")
        if not model.exists():
            model.write_bytes(data)
        for k,p in {"VISION":vision/"vision_bundle.mjs","LOADER":vision/"wasm/vision_wasm_internal.js","WASM":vision/"wasm/vision_wasm_internal.wasm","TASK":model}.items():
            html = html.replace("'"+k+"'","'"+enc(p)+"'")
    else:
        html = html.split("<script type=module>")[0].replace("id=hand","id=hand hidden")
    for k,w in enumerate([400,700],1):
        html = html.replace("FONT"+str(k),enc(n/f"@fontsource/amiri/files/amiri-arabic-{w}-normal.woff2"))
    html = html.replace("THREELIB",(n/"three/build/three.min.js").read_text(encoding="utf8") if lab>=0 else "")
    credits = "\n".join((n/f).read_text(encoding="utf8") for f in ["three/LICENSE","@fontsource/amiri/LICENSE","qrcode/license"])
    html += "<!--"+credits.replace("--","—")+"-->"
    payload = dict(bg=bg,pages=pages,paths=paths,names=names,labIndex=lab,pollIndex=poll)
    html = html.replace("DECK_DATA",json.dumps(payload).replace("<",r"\u003c"))
    out.mkdir(parents=True,exist_ok=True)
    (out/"show.html").write_text(html,encoding="utf8")
    (out/"story.json").write_text(json.dumps(slides,ensure_ascii=False,indent=2),encoding="utf8")
    if poll>=0:
        (out/"choices.json").write_text(json.dumps(names))
        for f in ["Start.cmd","live.cjs","package.json"]:
            shutil.copy(ASSETS/f,out/f)
    print(count, "source slides,",len(pages),"scenes. Inspect story.json and test show.html.")

if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--starts",nargs="+",type=int)
    p.add_argument("--assets",type=Path,default=ASSETS)
    p.add_argument("--pump-after",type=int)
    p.add_argument("--hand",action="store_true")
    build(p.parse_args())

