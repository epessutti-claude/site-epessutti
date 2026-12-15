"""Monta ofertas.json a partir de linhas [cat_idx, titulo, de, por, codigo_meli_la, id_imagem].
Uso: python3 build_ofertas.py linhas.json 2026-12-15T09:50:00-03:00 saida.json"""
import json, re, sys
CATS=['Games','Colecionáveis','Casa e Cozinha','Celulares e Eletrônicos','Beleza e Cuidado Pessoal','Esportes e Fitness','Eletrodomésticos']
R=json.load(open(sys.argv[1]))
assert len({r[4] for r in R})==len(R), "links repetidos"
def img(i):
    m=re.search(r'(\d+-ML[AB]\d+_\d+)',i); assert m, i
    return f"https://http2.mlstatic.com/D_Q_NP_2X_{m.group(1)}-AB.webp"
d={"atualizado":sys.argv[2],"categorias":CATS,"ofertas":[{"c":CATS[c],"t":t,"de":de,"por":por,"u":"https://meli.la/"+u,"img":img(im)} for c,t,de,por,u,im in R]}
json.dump(d,open(sys.argv[3],"w"),ensure_ascii=False,indent=1); print("ok",len(R))
