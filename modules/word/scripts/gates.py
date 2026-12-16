"""Project-specific visual reviews. Python 3.10+ standard library. No model or network calls."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

PROFILES = {
    "word": ("检查实际页面的首读层级、正文可读性、图文关系、跨页和裁切", "重开 DOCX 副本验证可编辑性，对照 PDF 逐页检查；核对原稿、图表和嵌入数据"),
    "deck": ("放映时标题、图表和正文可读，连续页面有主次变化", "逐页检查实际导出，核对页数、备注、数据与要求的可编辑对象"),
    "web": ("首屏能识别产品和主操作，窄屏仍有明确视觉顺序", "核对目标视口、折行溢出和关键操作，区分静态稿与实测"),
    "miniprogram": ("首屏突出业务主任务，胶囊和底部安全区不遮挡", "核对目标机型、小程序导航和关键流程，区分原型、开发工具与真机证据"),
    "app": ("常用操作易触达，主任务与次操作区分清楚", "检查目标系统安全区、键盘、返回和约定状态"),
    "poster": ("缩略图可辨主题，按目标尺寸可读时间地点和行动信息", "核对尺寸、裁切和交付用途，印刷时检查出血与印前规格"),
    "motion": ("首帧、节奏与镜头转换服务于叙事，字幕停留足够", "检查实际成片时长、帧率、音画、字幕和关键转场"),
    "infographic": ("图形编码与数据关系相符，图例贴近对应信息", "核对单位、量纲、来源、坐标轴及最终尺寸"),
    "social": ("缩略图焦点清楚，连续画面有变化", "核对平台裁切、内容顺序和安全区"),
    "other": ("按真实观看距离核对主次和阅读顺序", "按约定环境重新打开成品并实测交付要求"),
}
BASE = ["需求范围和必交项完整", "", "文字适合实际受众，无冗余套话，事实和素材可追溯", "", "模拟目标受众完成主要任务，指出影响验收的问题"]
WEIGHTS = dict(zip(("场景","层级","创意","排印","色彩","图文","文案","细节"), (20,20,15,10,10,10,10,5)))
ROLES = {"sample":["designer"],"full":["designer","client"],"final":["director"]}
NEXT = {"sample":"SAMPLE_OK","full":"FINAL_REVIEW","final":"ACCEPTED"}
FIELDS = ["需求原文","媒介","受众","用途","交付","审美","视觉决策","禁忌","验收项"]

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def digest(files):
    h = hashlib.sha256()
    for f in files:
        if not f.is_file() or not f.stat().st_size:
            raise ValueError(f"缺少有效证据 {f}")
        h.update(str(f).encode()+b'\0'+hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()

def require(ok, text):
    if not ok:
        raise ValueError(text)

def filled(value):
    return isinstance(value,str) and bool(value.strip())

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command",choices=["init","seal","review","status"])
    cli.add_argument("project",type=Path)
    cli.add_argument("input",nargs="?",type=Path,help="brief.json or one independent report")
    cli.add_argument("--artifact",nargs="+",type=Path)
    cli.add_argument("--render",nargs="+",type=Path)
    cli.add_argument("--proof",nargs="+",type=Path,default=[])
    cli.add_argument("--reference",nargs="+",type=Path,default=[])
    cli.add_argument("--phase",choices=["sample","full"],default="full")
    cli.add_argument("--rethink",help="After stagnation, record revised strategy")
    args=cli.parse_args()
    root=args.project.resolve()
    home=root/".design-review"
    state=home/"state.json"
    contract=home/"gates.json"
    design=root/"DESIGN.md"
    approval=root/"direction-approved.md"
    if args.command=="init":
        require(args.input and not state.exists() and not contract.exists(),"请提供 brief.json，已有项目用 status，勿覆盖")
        brief=read(args.input)
        require(isinstance(brief,dict) and all(filled(brief.get(k)) for k in FIELDS[:-1]),"需求、媒介、受众、用途、交付、审美、视觉决策、禁忌均须填写")
        medium=brief["媒介"]
        require(medium in PROFILES,"媒介可选 "+", ".join(PROFILES))
        checks=brief.get("验收项")
        require(isinstance(checks,dict) and checks and all(k in ('G1','G2','G3','G4','G5') and filled(v) for k,v in checks.items()),"验收项需为非空对象，键 G1 至 G5")
        weights=brief.get("权重",WEIGHTS)
        threshold=brief.get("及格线",90)
        require(isinstance(weights,dict) and weights.keys()==WEIGHTS.keys() and all(type(v)==int and v>0 for v in weights.values()) and sum(weights.values())==100,"八项正整数权重之和须为 100")
        require(type(threshold)==int and 1<=threshold<=100,"及格线应为 1 到 100")
        criteria=BASE.copy()
        criteria[1],criteria[3]=PROFILES[medium]
        gates={f'G{i}':v for i,v in enumerate(criteria,1)}
        for k,v in checks.items():
            gates[k]+='。'+v
        home.mkdir(parents=True,exist_ok=True)
        if not design.exists():
            design.write_text("# 项目设计规范\n\n"+"\n\n".join("## "+k+"\n"+brief[k] for k in FIELDS[:-1])+"\n\n## 验收标准\n"+"\n".join(f"- {k} {v}" for k,v in gates.items())+f"\n\n## 评分\n每项按十分制评分，加权及格线 {threshold}/100。任一硬条件不通过即返工。\n"+"、".join(f"{k} {v}%" for k,v in weights.items())+"\n",encoding="utf-8")
        else:
            print("已保留现有 DESIGN.md，请先读原文并协调本次需求")
        write(contract,dict(brief=brief,gates=gates,weights=weights,threshold=threshold))
        write(state,dict(status="READY",round=0,history=[],used=[],stalled=0))
        print("READY",design,contract)
        return
    s=read(state)
    cfg=read(contract)
    if args.command=="seal":
        require(args.artifact and args.render,"缺少成品或渲染图")
        require(args.phase!="full" or args.proof,"全稿需要实际技术检查证据")
        if cfg["brief"]["媒介"]=="word":
            if args.phase=="sample":
                require(len(args.render)==3 and len({hashlib.sha256(f.read_bytes()).digest() for f in args.render})==3,
                        "按 A B C 顺序提交三张不同的真实样稿图，每案一张，可拼页")
            else:
                require("winner" in s,"先完成三个 Word 方向的样稿评审")
                require(approval.read_text(encoding="utf8")==s["winner"],"选稿记录与样稿评审不符")
                require({".docx",".pdf"} <= {f.suffix.lower() for f in args.artifact},"请同时提供 DOCX 和实机导出的 PDF")
                args.reference.append(Path(s["selected"]))
                require(digest([Path(s["selected"])])==s["selected_digest"],"入选样稿已变更，请重新评选")
        if s["status"]=="RETHINK":
            require(filled(args.rethink),"已连续两轮无改善，先调整策略")
        if s["status"] in ("REWORK","RETHINK"):
            require(args.phase==s['phase'] or (s['phase']=='final' and args.phase=='full'),"返工不能跳过当前阶段")
        files={"作品":args.artifact,"实图":args.render,"技术证据":args.proof,"参考":args.reference,"设计依据":[design,contract]+([approval] if args.phase=="full" else [])}
        paths={k:[str(v.resolve()) for v in vals] for k,vals in files.items()}
        require(not set(paths["作品"]) & set(paths["实图"]) or cfg["brief"]["媒介"] in ("poster","social","infographic","other"),"请提供独立的实际渲染证据")
        for f in args.render:
            require(f.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.gif','.avif'),"实图必须是可查看的图片")
        rev=digest([Path(f) for group in paths.values() for f in group])
        if s['status'] in ('REWORK','RETHINK'):
            require(rev!=s.get('rev'),"返工后需要新证据，禁止原样重评")
        if args.rethink or s.get('phase')=='sample' and args.phase=='full':
            s['stalled']=0
            s.pop("quality",None)
        s.update(round=s['round']+1,phase=args.phase,rev=rev,files=paths,status="REVIEW",reports={},rethink=args.rethink)
        s.pop("fixes",None)
        s.pop("final",None)
    if 'files' in s:
        current=digest([Path(f) for group in s["files"].values() for f in group])
        require(current==s['rev'],"作品、证据或要求已变化；重新 seal 后再评审")
    if args.command=="review":
        require(s['status'] in ('REVIEW','FINAL_REVIEW') and args.input,"当前不接受评审报告")
        r=read(args.input)
        stage=s['phase']
        require(isinstance(r,dict) and r.get('rev')==s['rev'] and r.get('phase')==stage and r.get('round')==s['round'],"报告版本、轮次或阶段不符")
        role=r.get('role')
        require(role in ROLES[stage] and role not in s['reports'],"角色错误或已提交")
        require(filled(r.get('agent')) and r['agent'] not in s['used'] and r['agent'] not in ('self','root','/root'),"需全新独立评审者")
        require(isinstance(r.get('checks'),dict) and r['checks'].keys()==cfg['gates'].keys(),"须逐项提交 G1 至 G5")
        require(isinstance(r.get('scores'),dict) and r['scores'].keys()==cfg['weights'].keys(),"八项评分不全")
        for k,val in r['scores'].items():
            require(type(val) in (int,float) and 0<=val<=10,"单项分为 0 至 10")
        issues=[]
        for k,v in r['checks'].items():
            require(isinstance(v,dict) and type(v.get('pass'))==bool and filled(v.get('evidence')),k+" 缺少结论或定位证据")
            if not v['pass']:
                require(filled(v.get('fix')),k+" 未给出具体改法")
                issues.append([k,v['evidence'],v['fix']])
        score=round(sum(r['scores'][k]*w for k,w in cfg['weights'].items())/10,2)
        require(filled(r.get('reason')),"缺少评分依据")
        if score<cfg['threshold']:
            require(filled(r.get('fix')),"低分须给出具体改法")
            issues.append(["评分",r['reason'],r['fix']])
        if cfg["brief"]["媒介"]=="word" and stage=="sample" and not issues:
            choice=r.get("choice")
            require(choice in ("A","B","C"),"请评审指定唯一 choice A/B/C")
            image=Path(s["files"]["实图"]["ABC".index(choice)])
            s["selected"]=str(image)
            s["selected_digest"]=digest([image])
            s["winner"]=f"# 自动选稿 {choice}（非用户签字）\n\n{image}\n\n{r['reason']}\n"
            approval.write_text(s["winner"],encoding="utf8")
        s['used'].append(r['agent'])
        s['reports'][role]=dict(score=score,issues=issues)
        folder=home/str(s['round'])
        write(folder/(role+'.json'),r)
        if len(s['reports'])==len(ROLES[stage]):
            fixes=[i for v in s['reports'].values() for i in v['issues']]
            quality=[-len(fixes),min(v['score'] for v in s['reports'].values())]
            s['history'].append(dict(phase=stage,round=s['round'],rev=s['rev'],quality=quality,fixes=fixes,rethink=s.get("rethink")))
            if fixes:
                s['stalled']=s['stalled']+1 if 'quality' in s and quality<=s['quality'] else 0
                s['quality']=quality
                s['status']='RETHINK' if s['stalled']>=2 else 'REWORK'
                s['fixes']=fixes
                write(folder/'rework.json',fixes)
            else:
                s['status']=NEXT[stage]
                if stage=='full':
                    s.update(phase='final',reports={})
                if stage=='final':
                    s['final']=s['rev']
    if s['status'] in ('REVIEW','FINAL_REVIEW'):
        folder=home/str(s['round'])
        folder.mkdir(exist_ok=True)
        for role in ROLES[s['phase']]:
            if role in s['reports']:continue
            packet=folder/(role+'.task.json')
            if args.command!='status':
                write(packet,dict(phase=s['phase'],role=role,round=s['round'],rev=s['rev'],files=s['files'],criteria=cfg))
            print("待独立评审",packet)
    if args.command!='status':
        write(state,s)
    print(s['status'],s.get('fixes',[]),s.get('final',''))
    if s['status'] in ('RETHINK','REWORK') or (args.command=='status' and s['status']!='ACCEPTED'):
        sys.exit(2)

if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError) as exc:
        sys.exit("未通过："+str(exc))
