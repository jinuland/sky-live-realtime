"""Generate self-contained SVG diagrams using the bundled official AWS icons.
PNG previews are browser screenshots of the SVGs, so Korean labels stay legible.
"""
from pathlib import Path
from html import escape
import re

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/architecture'
W=210; H=166

def tr(pair,lang): return pair[0 if lang=='ko' else 1] if isinstance(pair,tuple) else pair

def txt(x,y,s,size=18,color='#334155',anchor='start',weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(s))}</text>'

def icon(name,x,y,prefix):
    if name in ['browser','person','edit','provider']:
        shapes={
          'browser':'<rect x="10" y="14" width="60" height="44" rx="5"/><path d="M10 26H70M28 69H52M40 58V69"/><circle cx="18" cy="20" r="1"/>',
          'person':'<circle cx="40" cy="25" r="12"/><path d="M15 68C15 42 65 42 65 68Z"/>',
          'edit':'<rect x="12" y="18" width="56" height="48" rx="5"/><path d="M12 31H68M25 18L32 31M43 18L50 31M37 41L50 49L37 57Z"/>',
          'provider':'<rect x="10" y="12" width="60" height="56" rx="8"/><path d="M29 29L20 40L29 51M51 29L60 40L51 51M45 25L35 55"/>'}
        return f'<g transform="translate({x},{y}) scale(.8)" fill="#eff6ff" stroke="#52708e" stroke-width="3" stroke-linejoin="round">{shapes[name]}</g>'
    s=(OUT/'icons'/f'{name}.svg').read_text()
    s=re.sub(r'<\?xml[^>]*>','',s).strip()
    # Embedded SVGs have independent coordinates; prefix IDs for repeated services.
    for id_ in sorted(set(re.findall(r'\bid="([^"]+)"',s)),key=len,reverse=True):
        s=s.replace('id="'+id_+'"','id="'+prefix+'-'+id_+'"').replace('#'+id_,'#'+prefix+'-'+id_)
    s=re.sub(r'<svg\b[^>]*>',f'<svg x="{x}" y="{y}" width="64" height="64" viewBox="0 0 80 80">',s,count=1)
    return s

class Diagram:
    def __init__(self,name,title,subtitle,footer,height=1060,current=False):
        self.name=name;self.title=title;self.subtitle=subtitle;self.footer=footer;self.height=height;self.current=current
        self.nodes={};self.edges=[];self.notes=[]
    def node(self,id_,kind,x,y,title,desc):self.nodes[id_]={'kind':kind,'x':x,'y':y,'title':title,'desc':desc};return self
    def port(self,id_,side):
        n=self.nodes[id_];x=n['x'];y=n['y'];return {'L':(x,y+H/2),'R':(x+W,y+H/2),'T':(x+W/2,y),'B':(x+W/2,y+H)}[side]
    def edge(self,a,b,label='',via=(),s='R',t='L',at=None,both=False,dashed=False):
        self.edges.append((self.port(a,s),self.port(b,t),label,via,at,both,dashed));return self
    def note(self,x,y,content):self.notes.append((x,y,content));return self
    def render(self,lang):
        title=tr(self.title,lang);sub=tr(self.subtitle,lang)
        svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1560" height="{self.height}" viewBox="0 0 1560 {self.height}" role="img" aria-labelledby="title desc">',f'<title id="title">{escape(title)}</title><desc id="desc">{escape(sub)}</desc>',
        '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto-start-reverse" markerUnits="userSpaceOnUse"><path d="M1 1L9 5L1 9Z" fill="#64748b"/></marker></defs>',
        '<rect width="1560" height="100%" fill="#fff"/>', '<g font-family="Arial, Apple SD Gothic Neo, Noto Sans KR, sans-serif">',
        txt(52,57,title,30,'#162436',weight=700),txt(52,92,sub,19),'<path d="M52 114H1508" stroke="#dbe4ee"/>']
        badge=tr(('현재 구현','IMPLEMENTED') if self.current else ('확장 설계 · 별도 구현','EXTENSION DESIGN'),lang)
        color='#12805c' if self.current else '#b56205';bg='#e9f7f0' if self.current else '#fff5e5'
        svg.extend([f'<rect x="1190" y="29" width="318" height="34" rx="17" fill="{bg}"/>',txt(1349,52,badge,16,color,'middle',700)])
        for p,q,label,via,at,both,dashed in self.edges:
            points=[p,*via,q];d='M'+' L'.join(f'{x},{y}' for x,y in points)
            svg.append(f'<path d="{d}" fill="none" stroke="#64748b" stroke-width="2.1" stroke-linejoin="round" marker-end="url(#arrow)"'+(' marker-start="url(#arrow)"' if both else '')+(' stroke-dasharray="7 5"' if dashed else '')+'/>')
            if label:
                x,y=at or ((p[0]+q[0])/2,(p[1]+q[1])/2-13);label=tr(label,lang);lw=max(50,len(label)*(16 if lang=='ko' else 8.6))
                svg.extend([f'<rect x="{x-lw/2-5}" y="{y-17}" width="{lw+10}" height="25" rx="4" fill="#fff"/>',txt(x,y,label,16,'#475569','middle')])
        for id_,n in self.nodes.items():
            x=n['x'];y=n['y'];external=n['kind']=='provider'
            svg.append(f'<g id="node-{id_}"><rect x="{x}" y="{y}" width="{W}" height="{H}" rx="12" fill="'+('#f8fafc' if external else '#ffffff')+'" stroke="'+('#7c91a8' if external else '#d7e0eb')+'" stroke-width="1.5"'+(' stroke-dasharray="5 4"' if external else '')+'/>')
            svg.append(icon(n['kind'],x+(W-64)/2,y+13,self.name+'-'+id_))
            titles=tr(n['title'],lang).split('|');descs=tr(n['desc'],lang).split('|')
            for i,line in enumerate(titles):svg.append(txt(x+W/2,y+101+i*23,line,18 if len(line)>=18 else 20,'#172b42','middle',600))
            dy=y+131 if len(titles)==1 else y+147
            for i,line in enumerate(descs):svg.append(txt(x+W/2,dy+i*19,line,16,'#52647b','middle'))
            svg.append('</g>')
        for x,y,content in self.notes:svg.append(txt(x,y,tr(content,lang),16,'#52708e',weight=600))
        svg+=['<path d="M52 '+str(self.height-76)+'H1508" stroke="#dbe4ee"/>',txt(52,self.height-45,tr(self.footer,lang),17),txt(52,self.height-20,'AWS Architecture Icons · 2026-07-31 | Generic blue icons represent application / human / external components.',13,'#6b7b8f'),'</g></svg>']
        (OUT/f'{self.name}.{lang}.svg').write_text('\n'.join(svg))
        return self

D=[]
d=Diagram('current',('AWS에서 AI 라이브 호스트 서빙','Serve AI live hosts on AWS'),('현재 구현: 웹·운영 API·상주 GPU를 분리하고, 생성한 MP4를 이어 재생합니다.','Current implementation: separate web, control API and resident GPU; play generated MP4 clips in sequence.'),('화살표: 요청·데이터 흐름. GPU에는 수신 포트 없이 S3 폴링과 SSM을 사용합니다.','Arrows show request/data flow. GPU control uses S3 polling and SSM; no inbound GPU ports.'),current=True)
d.node('viewer','browser',70,180,('시청자','Viewer'),('웹 접속','Open website')).node('cdn','cloudfront',370,180,'Amazon CloudFront',('웹 배포','Website delivery')).node('static','s3',670,180,'Amazon S3',('정적 웹 파일','Static website files'))
d.node('operator','person',70,470,('운영자','Operator'),('호스트·상품·언어 선택','Host / product / language')).node('api','api',370,470,'Amazon API Gateway',('공개 채팅·운영 요청','Public chat / controls')).node('lambda','lambda',670,470,'AWS Lambda',('권한·상태·미디어 URL','Auth / state / media URLs')).node('state','s3',970,470,'Amazon S3',('비공개 상태·참조 사진','Private state / references'))
d.node('player','browser',70,760,('시청자 재생','Viewer playback'),('다음 클립 미리 읽기','Preload the next clip')).node('clips','s3',670,760,'Amazon S3',('네이티브 A/V MP4','Native A/V MP4 clips')).node('gpu','ec2',970,760,'Amazon EC2',('B200 / B300 · FastH3','B200 / B300 · FastH3')).node('llm','bedrock',1270,760,'Amazon Bedrock',('대사·댓글 답변 계획','Dialogue / chat planning'))
d.edge('viewer','cdn',('웹','Web')).edge('cdn','static',('OAC','OAC')).edge('viewer','api',('조회·채팅','Poll / chat'),[(175,398),(475,398)],s='B',t='T',at=(325,382)).edge('operator','api').edge('api','lambda').edge('lambda','state').edge('state','gpu',('읽기·쓰기','Read / write'),s='B',t='T',at=(1160,710),both=True).edge('gpu','llm',('계획','Plan'),both=True).edge('gpu','clips',('게시','Publish'),s='L',t='R').edge('clips','player',('서명 URL로 MP4 재생','Play MP4 via signed URL'),s='L',t='R').edge('api','player',('상태·재생 URL','State / playback URLs'),[(475,690),(175,690)],s='B',t='T',at=(350,674))
D.append(d)

d=Diagram('content-paths',('콘텐츠 계획 하나로 여러 제작 경로','One content plan, multiple production paths'),('공통 입력과 원본·비용·검수 기록을 유지하면서 모델과 배포 경로를 비교합니다.','Keep shared references, originals, timings, costs and review metadata across production paths.'),('SQS와 외부 모델 어댑터는 확장 설계입니다. 현재 워커는 S3 상태를 직접 읽습니다.','SQS and provider adapters are proposed extensions. The current worker reads S3 state directly.'))
d.node('plan','bedrock',70,180,'Amazon Bedrock',('호스트·상품 콘텐츠 계획','Host / product content plan')).node('queue','sqs',370,180,'Amazon SQS',('생성 작업 분배','Generation jobs')).node('live','ec2',670,180,'Amazon EC2',('FastH3 라이브 생성','FastH3 live generation')).node('batch','ec2',670,470,'Amazon EC2',('FastH3 고품질 배치','FastH3 quality batch')).node('vendor','provider',670,760,'Kling / Seedance',('공급사 API 어댑터','Provider API adapter')).node('store','s3',970,470,'Amazon S3',('원본·메타데이터','Originals / metadata')).node('review','person',1270,470,('사람 검수','Human review'),('제품·음성·동작 확인','Product / audio / motion')).node('broadcast','ivs',1270,760,'Amazon IVS',('방송 재생 큐','Broadcast playback')).node('finished','mediaconvert',970,760,'AWS Elemental|MediaConvert',('광고·쇼츠 완성본','Finished ads / shorts'))
d.edge('plan','queue').edge('queue','live').edge('queue','batch',via=[(475,420),(620,420),(620,553)],s='B').edge('queue','vendor',via=[(475,843)],s='B').edge('live','store',via=[(775,410),(1075,410)],s='B',t='T').edge('batch','store').edge('vendor','store',via=[(900,843),(900,680),(1075,680)],t='B').edge('store','review').edge('review','broadcast',s='B',t='T').edge('review','finished',via=[(1375,700),(1075,700)],s='B',t='T')
D.append(d)

d=Diagram('ivs',('Amazon IVS 쇼핑 방송과 댓글 응답','Amazon IVS shopping broadcast and chat responses'),('생성 버퍼와 연속 송출을 분리해 시청자 모두에게 하나의 방송을 전달합니다.','Separate generation buffering from continuous transmission to deliver one shared broadcast.'),('IVS 전달 지연에 대사·영상 생성·대기열 시간이 추가됩니다. 아래는 별도 구현할 확장 구조입니다.','Dialogue planning, generation and queue time add to IVS transport latency. This is an extension design.'),height=850)
d.node('gpu','ec2',70,180,'Amazon EC2',('상주 FastH3 생성','Resident FastH3 worker')).node('buffer','s3',370,180,'Amazon S3',('검수된 클립·버퍼','Reviewed clip buffer')).node('sender','ecs',670,180,'Amazon ECS',('연속 송출 · FFmpeg','Continuous FFmpeg sender')).node('ivs','ivs',970,180,'Amazon IVS',('저지연 채널','Low-latency channel')).node('player','browser',1270,180,'IVS Player',('시청자 재생','Shared viewer playback'))
d.node('chat','ivs',1270,550,'Amazon IVS Chat',('시청자 질문','Viewer questions')).node('collector','ecs',970,550,'Amazon ECS',('채팅 수집·하나 선택','Collect / select a question')).node('planner','bedrock',670,550,'Amazon Bedrock',('답변·다음 시연 계획','Response / next scene')).node('queue','sqs',370,550,'Amazon SQS',('선택된 응답 작업','Selected response jobs'))
d.edge('gpu','buffer').edge('buffer','sender').edge('sender','ivs','RTMPS').edge('ivs','player').edge('player','chat','WebSocket',s='B',t='T',at=(1440,465)).edge('chat','collector',s='L',t='R').edge('collector','planner',s='L',t='R').edge('planner','queue',s='L',t='R').edge('queue','gpu',via=[(175,633)],s='L',t='B')
d.note(70,754,('버퍼 부족: 검수된 대기 영상으로 연결 · 호스트 전환: 미리 만든 소개 영상 사용','Buffer underrun: reviewed holding clips. Host transition: prebuilt introduction clips.'))
D.append(d)

d=Diagram('elemental',('Elemental 기반 방송 편성과 전달','Elemental broadcast scheduling and delivery'),('AI 생성 큐의 출력을 라이브 입력으로 바꾸고, 인코딩·패키징·CDN 전달을 연결합니다.','Turn a generated playlist into a continuous input, then encode, package and deliver through a CDN.'),('MediaLive는 라이브 인코딩, MediaPackage는 패키징과 원본 제공을 담당합니다.','MediaLive provides live encoding; MediaPackage packages streams and provides the origin.'),height=800)
d.node('clips','s3',70,180,'Amazon S3',('생성 클립·편성 큐','Generated clip playlist')).node('sender','ecs',370,180,'Amazon ECS',('연속 스트림 송출','Continuous stream sender')).node('live','medialive',670,180,'AWS Elemental|MediaLive',('라이브 인코딩','Live encoding')).node('pack','mediapackage',970,180,'AWS Elemental|MediaPackage',('패키징·원본','Packaging / origin')).node('cdn','cloudfront',1270,180,'Amazon CloudFront',('시청자 전달','CDN delivery')).node('view','browser',1270,500,('웹·모바일 시청','Web / mobile viewers'),('방송 재생','Broadcast playback'))
d.edge('clips','sender').edge('sender','live',('라이브 입력','Live input')).edge('live','pack').edge('pack','cdn').edge('cdn','view',('HLS 등','e.g. HLS'),s='B',t='T',at=(1440,435)).note(70,560,('입력 프로토콜·출력 패키지·이중화·DRM은 선택한 채널 규격에 맞춰 구성합니다.','Select compatible ingest, output packaging, redundancy and DRM for the intended channel.')).note(70,602,('AI 생성 지연과 편성 버퍼는 송출 앞단에서 별도로 관리합니다.','Manage AI generation latency and playlist buffers upstream of the live sender.'))
D.append(d)

d=Diagram('quality',('FastH3 고품질 광고·쇼츠 제작','Higher-quality FastH3 ads and shorts'),('라이브 시간 제한을 풀고, 고해상도·여러 후보·장면별 참조를 검수해 완성본을 만듭니다.','Relax live deadlines; review higher-resolution candidates and shot-specific references before editing.'),('MediaConvert는 인코딩·출력·자막을 처리합니다. 제품 형태·동작은 생성과 사람 검수에서 확인합니다.','MediaConvert handles encoding, outputs and captions; generation and human review address product/motion fidelity.'),height=850)
d.node('step','step',70,180,'AWS Step Functions',('콘티·작업 흐름','Storyboard / workflow')).node('queue','sqs',370,180,'Amazon SQS',('배치 생성 작업','Batch generation jobs')).node('gpu','ec2',670,180,'Amazon EC2',('FastH3 고품질 후보','FastH3 quality candidates')).node('masters','s3',970,180,'Amazon S3',('원본·여러 후보','Masters / candidates')).node('review','person',1270,180,('사람 검수','Human review'),('제품 재현·음성·컷 선택','Fidelity / audio / selection'))
d.node('edit','edit',1270,550,('영상 편집','Video editing'),('컷·자막·효과음','Cuts / captions / sound')).node('convert','mediaconvert',970,550,'AWS Elemental|MediaConvert',('MP4·화질별 출력','MP4 / adaptive outputs')).node('output','s3',670,550,'Amazon S3',('완성본 보관','Finished outputs')).node('cdn','cloudfront',370,550,'Amazon CloudFront',('완성 영상 전달','Finished-video delivery')).node('view','browser',70,550,('웹·모바일 시청','Web / mobile viewers'),('광고·쇼츠 재생','Ads / shorts playback'))
d.edge('step','queue').edge('queue','gpu').edge('gpu','masters').edge('masters','review').edge('review','edit',s='B',t='T').edge('edit','convert',s='L',t='R').edge('convert','output',s='L',t='R').edge('output','cdn',s='L',t='R').edge('cdn','view',s='L',t='R')
D.append(d)

d=Diagram('marketplace',('AWS Marketplace로 Kling·Seedance 연결','Connect Kling and Seedance through AWS Marketplace'),('Marketplace에서 SaaS를 구독하고, 서버에서 공급사 API의 비동기 작업을 처리합니다.','Subscribe to provider SaaS, then handle asynchronous provider API jobs from your server.'),('점선 카드는 외부 공급사입니다. Marketplace 구독이 이 저장소에 모델 가중치를 설치하지는 않습니다.','Dashed cards are external providers. Marketplace subscriptions do not install model weights in this repository.'))
d.node('market','marketplace',70,180,'AWS Marketplace',('SaaS 구독·계약','SaaS subscription / contract')).node('secrets','secrets',670,180,'AWS Secrets Manager',('공급사 API 키','Provider API credentials')).node('request','person',70,470,('제작 요청','Production request'),('콘티·참조·출력 조건','Storyboard / references')).node('flow','step',370,470,'AWS Step Functions',('제출·대기·재시도','Submit / wait / retry')).node('adapter','lambda',670,470,'AWS Lambda / ECS',('공급사 API 어댑터','Provider API adapter')).node('provider','provider',1270,470,'Kling / Seedance',('외부 공급사 API','External provider API'))
d.node('store','s3',970,760,'Amazon S3',('결과 원본·메타데이터','Result originals / metadata')).node('review','person',670,760,('검수·모델 비교','Review / compare'),('제품·음성·지연·비용','Product / audio / time / cost')).node('output','edit',370,760,('광고·방송 삽입','Ads / broadcast insert'),('검수한 영상만 배포','Publish reviewed video'))
d.edge('request','flow').edge('flow','adapter').edge('adapter','provider',('비동기 작업 제출','Submit async job'),at=(1080,535)).edge('secrets','adapter',('서버에서 읽기','Server-side access'),s='B',t='T',at=(890,420)).edge('market','provider',('계약·이용 권한','Contract / access'),[(175,400),(1375,400)],s='B',t='T',at=(1120,382),dashed=True).edge('provider','adapter',('상태 조회·Webhook','Status / webhook'),[(1375,700),(775,700)],s='B',t='B',at=(1120,685)).edge('adapter','store',('만료 전 원본 보관','Store before URL expiry'),[(775,730),(1075,730)],s='B',t='T',at=(1100,718)).edge('store','review',s='L',t='R').edge('review','output',s='L',t='R')
D.append(d)

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    for diagram in D:
        for locale in ['ko','en']:diagram.render(locale)
    html='<html><head><meta charset="utf-8"><style>body{margin:0;background:#e8edf3}section{margin:0 0 32px;background:white;width:1560px}svg{display:block}</style></head><body>'
    for d in D:
        for lang in ['ko','en']:
            name=d.name+'.'+lang;html+=f'<section id="{name}">'+(OUT/f'{name}.svg').read_text()+'</section>'
    html+='</body></html>';(ROOT/'output/architecture/preview.html').write_text(html)
    print('Generated 12 self-contained AWS-icon SVGs and browser preview')
