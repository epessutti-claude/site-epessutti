// Cole no javascript_tool numa página https://www.mercadolivre.com.br/ofertas?category=<ID>
// Troque K pela chave da categoria. Guarda tudo em localStorage e mostra as melhores (nota >= 4.5).
const K='CHAVE';
const num=el=>{if(!el)return null;const f=el.querySelector('.andes-money-amount__fraction'),c=el.querySelector('.andes-money-amount__cents');return parseFloat((f?f.textContent.replace(/\./g,''):'0')+'.'+(c?c.textContent:'0'))};
const out=[...document.querySelectorAll('.poly-card')].map(x=>{const a=x.querySelector('.poly-component__title');const href=(a&&a.href||'').split('?')[0].split('#')[0];const img=x.querySelector('img');const src=(img&&(img.getAttribute('data-src')||img.src)||'').split('?')[0];const de=num(x.querySelector('.andes-money-amount--previous'));const por=num(x.querySelector('.poly-price__current .andes-money-amount'));const rv=x.querySelector('.poly-component__review-compacted');return {t:a?a.textContent.trim():'',u:href,img:src,de,por,rv:rv?rv.textContent.trim():''}}).filter(o=>o.de&&o.por&&o.u&&!o.u.includes('click1'));
localStorage.setItem('__q_'+K,JSON.stringify(out));
out.map((o,i)=>[i,Math.floor((1-o.por/o.de)*100),o]).filter(a=>parseFloat(a[2].rv)>=4.5).sort((a,b)=>b[1]-a[1]).slice(0,14).map(a=>a[0]+':'+a[1]+'%|'+a[2].por+'|'+a[2].t.slice(0,40)+'|'+a[2].rv.slice(0,10)).join('\n')
