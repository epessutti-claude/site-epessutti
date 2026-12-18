"""Monta ofertas.json a partir de linhas [cat_idx, titulo, de, por, codigo_meli_la, id_imagem, url_ou_id_ML, pix].
A 7ª coluna (URL do produto no Mercado Livre ou o código MLB) é opcional, mas recomendada.
A 8ª (true/false) diz se o preço "por" só vale pagando no Pix: o card mostra "no Pix".

Uso: python3 build_ofertas.py linhas.json 2026-12-15T09:50:00-03:00 saida.json

Regra: nenhum produto do dia anterior pode voltar. Se o arquivo de saída já existe
(é a lista de ontem), o script compara código MLB, foto e título e para se houver repetido.
Para liberar de propósito: PERMITIR_REPETIDOS=1."""
import json, os, re, sys, unicodedata
CATS=['Games','Colecionáveis','Casa e Cozinha','Celulares e Eletrônicos','Beleza e Cuidado Pessoal','Esportes e Fitness','Eletrodomésticos']
R=json.load(open(sys.argv[1]))
assert len({r[4] for r in R})==len(R), "links repetidos"

def img_id(i):
    m=re.search(r'(\d+-ML[A-Z]\d+_\d+)',i); assert m, i
    return m.group(1)

def ml_id(u):
    m=re.search(r'(ML[AB])-?(\d{6,})',u or '')
    return m.group(1)+m.group(2) if m else None

def norm(t):
    t=unicodedata.normalize('NFKD',t.lower()).encode('ascii','ignore').decode()
    return ' '.join(re.findall(r'[a-z0-9]+',t))[:40]

saida=sys.argv[3]
if os.path.exists(saida) and not os.environ.get('PERMITIR_REPETIDOS'):
    ontem=json.load(open(saida))
    chaves=set()
    for o in ontem.get('ofertas',[]):
        chaves.add(('img',img_id(o['img']))); chaves.add(('t',norm(o['t'])))
        if o.get('id'): chaves.add(('id',o['id']))
    rep=[r[1] for r in R if ('img',img_id(r[5])) in chaves or ('t',norm(r[1])) in chaves
         or (len(r)>6 and ml_id(r[6]) and ('id',ml_id(r[6])) in chaves)]
    if rep:
        sys.exit("ERRO: produtos que já estavam na lista de ontem (%s):\n- %s\nTroque esses itens por outros."%(ontem.get('atualizado','?'),'\n- '.join(rep)))

def img(i): return f"https://http2.mlstatic.com/D_Q_NP_2X_{img_id(i)}-AB.webp"
ofertas=[]
for r in R:
    c,t,de,por,u,im=r[:6]
    o={"c":CATS[c],"t":t,"de":de,"por":por,"u":"https://meli.la/"+u,"img":img(im)}
    if len(r)>6 and ml_id(r[6]): o["id"]=ml_id(r[6])
    if len(r)>7 and r[7]: o["pix"]=True
    ofertas.append(o)
d={"atualizado":sys.argv[2],"categorias":CATS,"ofertas":ofertas}
json.dump(d,open(saida,"w"),ensure_ascii=False,indent=1); print("ok",len(R))
