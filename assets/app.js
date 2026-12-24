
const money = v => v.toLocaleString('pt-BR',{style:'currency',currency:'BRL'});
const num = id => Number(document.getElementById(id)?.value || 0);
document.querySelectorAll('[data-calc]').forEach(btn => btn.addEventListener('click', () => {
  const kind = btn.dataset.calc;
  if (kind === 'pix') {
    const valor=num('pix-valor'), n=Math.max(1,num('pix-parcelas')), taxa=num('pix-taxa')/100;
    const parcela = taxa === 0 ? valor/n : valor*taxa/(1-Math.pow(1+taxa,-n));
    const total=parcela*n;
    document.getElementById('pix-result').textContent = `${n}x de ${money(parcela)} = ${money(total)}. Juros estimados: ${money(total-valor)} (${valor?((total/valor-1)*100).toFixed(1).replace('.',','):0}% acima do valor à vista), sem IOF e tarifas.`;
  }
  if (kind === 'orcamento') {
    const renda=num('orc-renda');
    document.getElementById('orc-result').textContent = `Necessidades (50%): ${money(renda*.5)} · Desejos (30%): ${money(renda*.3)} · Futuro e dívidas (20%): ${money(renda*.2)}. Use como referência, não como regra rígida.`;
  }
  if (kind === 'reserva') {
    const meta=num('res-gasto')*num('res-meses'), falta=Math.max(0,meta-num('res-guardado')), aporte=num('res-aporte');
    const meses = falta===0 ? 0 : (aporte>0 ? Math.ceil(falta/aporte) : null);
    document.getElementById('res-result').textContent = `Meta: ${money(meta)}. Falta: ${money(falta)}.` + (meses===0?' Você já alcançou a meta.':meses?` Com esse aporte, cerca de ${meses} meses, sem considerar rendimentos.`:' Informe um aporte mensal para estimar o prazo.');
  }
}));
const searchInput=document.getElementById('search-input');
if(searchInput){
  let index=[];
  fetch('/assets/search-index.json').then(r=>r.json()).then(d=>{index=d;render('')});
  const render=q=>{
    const term=q.trim().toLowerCase();
    const found=index.filter(a=>!term || (a.title+' '+a.description+' '+a.category+' '+a.tags).toLowerCase().includes(term));
    document.getElementById('search-results').innerHTML=found.length?found.map(a=>`<article class="card"><p class="eyebrow">${a.category}</p><h3><a href="${a.url}">${a.title}</a></h3><p>${a.description}</p></article>`).join(''):'<p>Nenhum artigo encontrado. Tente outro termo.</p>';
  };
  searchInput.addEventListener('input',e=>render(e.target.value));
}
