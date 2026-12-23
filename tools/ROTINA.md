# Rotina diária do Quedômetro

Passo a passo que a tarefa agendada segue todo dia. Tudo em português.

## Repositórios
- `epessutti-claude/site-epessutti`, branch **gh-pages**: scripts, roteiros e vídeos. Push em `ofertas/videos/roteiros.json` dispara o workflow "Gerar Reels das ofertas", que narra com Gemini e grava `ofertas/videos/out/<id>.mp4`.
- `quedometro/quedometro.github.io`, branch **main**: o site (https://quedometro.github.io/). Só o `ofertas.json` muda por dia.

## 1. Coletar ofertas (Chrome do usuário, logado no Mercado Livre)
Para cada categoria, abrir `https://www.mercadolivre.com.br/ofertas?category=<ID>` e rodar `tools/coletar_ml.js` (troque `K`):

| Chave | ID | Categoria no site |
|---|---|---|
| games | MLB1144 | Games |
| brinq | MLB1132 | Colecionáveis (só LEGO, Hot Wheels, Barbie, Funko, Pokémon e afins) |
| casa | MLB1574 | Casa e Cozinha |
| cel | MLB1051 | Celulares e Eletrônicos |
| bel | MLB1246 | Beleza e Cuidado Pessoal |
| esp | MLB1276 | Esportes e Fitness |
| ele | MLB5726 | Eletrodomésticos |

Escolher 3 a 5 por categoria (cerca de 30 no total): nota 4,5 ou mais, produto que combina com a categoria, marca conhecida quando possível, sem itens patrocinados (`click1`).

**Sem repetir o dia anterior:** antes de escolher, ler o `ofertas.json` atual do `quedometro.github.io` (é a lista de ontem) e descartar qualquer produto que já esteja nele (mesmo produto, mesma foto ou mesmo código MLB). O `build_ofertas.py` confere isso e para com erro se sobrar algum repetido.

### Preço só no Pix
Muitos cards da página de ofertas mostram o preço **no Pix** (no cartão sai mais caro). O `coletar_ml.js` marca isso como `pix` e a listagem mostra "PIX" ao lado do preço. Nesses itens:
- em `linhas.json`, a 8ª coluna é `true` (o site mostra "no Pix" ao lado do preço);
- no roteiro, copie `"pix": true` para o vídeo (o gerador escreve "no Pix" ao lado do preço) e diga "no Pix" na fala e na legenda (ex.: "por R$ 673,98 no Pix").
Nunca apresente preço de Pix como preço normal.

## 2. Links de afiliado
Abrir `https://www.mercadolivre.com.br/afiliados/linkbuilder#hub`, preencher o textarea com as URLs (uma por linha, setter nativo + evento `input`), clicar em **Gerar**. Os links `https://meli.la/...` saem, na mesma ordem, num textarea que contém "meli.la". Conferir: mesma quantidade, nenhum repetido. **O gerador aceita no máximo uns 30 links por vez**: com mais que isso o botão Gerar não faz nada. Gere em dois lotes (por exemplo 16 + 15) e junte as listas na ordem.

Saída do JavaScript: evitar `=` e `?` no texto devolvido (o Chrome bloqueia como "query string") e devolver no máximo ~900 caracteres por vez.

## 3. Site

> O site também tem `cupom.json` (seção de cupom de afiliado, montada à mão). A rotina diária não mexe nesse arquivo nem na seção do cupom no index.html.
Montar `linhas.json` com `[cat_idx, título curto e limpo, de, por, código meli.la, id da imagem, URL do produto no ML]` e rodar:
`python3 tools/build_ofertas.py linhas.json <ISO com -03:00> ofertas.json` no clone do `quedometro.github.io`, commit e push na `main`. Copiar o mesmo arquivo para `ofertas/ofertas.json` no gh-pages.

## 4. Top 5 e roteiros

> **Suspenso desde 22/12/2026:** a rotina diária só atualiza o site (seções 1 a 3). Reels e publicação no Instagram não são mais feitos aqui; o Evandro passou a publicação para outra IA (Muse). Não rode esta seção sem pedido dele.

`python3 tools/selecionar.py 5 2` (maior % de desconto, no máximo 2 por categoria; já pula qualquer produto que virou Reel nos últimos 7 dias). Escrever `ofertas/videos/roteiros.json` no mesmo formato do dia anterior:
- id `AAAA-MM-DD-slug`; copiar o `id` da oferta (código MLB) para o campo `ml_id` do vídeo; cenas: gancho, preco, texto (% OFF), texto (fato do título), texto "O preço pode mudar *a qualquer momento*", cta "Link na bio";
- `fala` com números por extenso; só fatos que estão no título ou no preço, nada inventado;
- legenda com "🔗 Link na bio, na aba <categoria>.", "Preço do dia, pode mudar a qualquer momento." e "#publi Contém link de afiliado.".
Commit e push no gh-pages (sem `[skip ci]`) e esperar o workflow terminar (`gh run list -R epessutti-claude/site-epessutti`).

Narração: **só Gemini**. Se a cota acabar, publicar só os vídeos que ficaram prontos (no máximo 5). Nunca usar outra voz.

## 5. Publicar no Instagram @quedometro (Chrome) — espaçado

> **Suspenso desde 22/12/2026:** a rotina diária só atualiza o site (seções 1 a 3). Reels e publicação no Instagram não são mais feitos aqui; o Evandro passou a publicação para outra IA (Muse). Não rode esta seção sem pedido dele.

Em 18/12/2026 a conta foi suspensa por publicar demais em pouco tempo (5 Reels seguidos). Por isso a publicação é **espaçada ao longo do dia**:

| Horário | Quem publica | O quê |
|---|---|---|
| 8h33 | rotina principal | **1 Reel**: o de maior desconto do dia |
| ~14h41 | tarefa "Quedômetro: Reel da tarde" | o próximo de maior desconto ainda não publicado |
| ~19h23 | tarefa "Quedômetro: Reel da noite" | o próximo de maior desconto ainda não publicado |

Limites (valem para todas as tarefas):
- **No máximo 3 Reels por dia** e **1 por execução**. Os outros vídeos do dia ficam prontos em `ofertas/videos/out/` para o Evandro postar pelo celular, se quiser.
- **Pelo menos 4 horas** desde o último Reel do perfil. Se for menos, não publique.
- Antes de publicar, abra https://www.instagram.com/quedometro/reels/ e veja quais Reels de hoje já estão no perfil (compare pela primeira linha da legenda). Nunca publique o mesmo duas vezes.
- Se o Instagram mostrar "Não foi possível compartilhar", pedir verificação, código, CAPTCHA, ou abrir página de suspensão/apelação: **pare na hora, não tente de novo** e avise o Evandro. Nunca resolva CAPTCHA.

Depois que o workflow acabar, faça `git pull` no gh-pages para ter os mp4 em `ofertas/videos/out/`.

Para o vídeo escolhido, use `find` para pegar as referências (elas mudam a cada janela) e clique por `ref`, não por coordenada:
1. Em https://www.instagram.com/quedometro/, link "Postar".
2. `file_upload` do mp4 no `file-input` que aparece dentro do diálogo "Criar novo post".
3. Botão "Selecionar corte" → botão "Original" (sem isso o Reel sai quadrado) → "Avançar".
4. Na tela "Editar", conferir no print que o vídeo está em pé (9:16) → "Avançar".
5. Clicar no textbox "Adicione uma legenda...", digitar a legenda do roteiro → "Compartilhar".
6. Esperar ~50 s até aparecer "Seu reel foi compartilhado." → "Concluir".

## Regras
- Nunca digitar senha. Se o Mercado Livre ou o Instagram pedirem login, parar e avisar.
- Não apagar posts sem pedir.
- Nunca repetir no site produto da lista do dia anterior, nem em Reel produto que já virou Reel nos últimos 7 dias.
- No fim, mandar um resumo curto: quantas ofertas no site, qual Reel saiu e qualquer problema.
