#!/usr/bin/env python3
"""Gera o blog estático Benson Negócios & IA a partir de artigos-src/*.md."""
import html, json, re, shutil
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).parent
SRC = ROOT / "artigos-src"
OUT = ROOT / "site"
BASE = "https://matheusbenson3-cmyk.github.io"
SITE = "Benson Negócios & IA"
AUTHOR = "Matheus Benson"
TODAY = "2026-12-24"

CATS = {
    "Financas": ("financas", "Finanças", "Orçamento, crédito, juros e decisões do dia a dia explicadas com contas claras, exemplos práticos e sem promessa milagrosa."),
    "Negocios": ("negocios", "Negócios", "Gestão simples para MEI e pequenos negócios: caixa, preço, impostos, organização financeira e decisões com menos improviso."),
    "Inteligencia Artificial": ("inteligencia-artificial", "Inteligência Artificial", "IA aplicada à vida real e ao pequeno negócio, com usos úteis, limites, custos, privacidade e revisão humana."),
    "Seguranca Digital": ("seguranca-digital", "Segurança Digital", "Proteção contra golpes, senhas, Pix, contas e fraudes digitais com passos práticos para você e sua família."),
}

def esc(s): return html.escape(str(s), quote=True)

def inline(s):
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", s)
    def link(m):
        text, url = m.group(1), m.group(2).replace("&amp;", "&")
        ext = ' target="_blank" rel="noopener noreferrer"' if url.startswith("http") and BASE not in url else ""
        return f'<a href="{esc(url)}"{ext}>{text}</a>'
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)", link, s)
    return s

def slugify(s):
    s = s.lower()
    for a,b in [("áàâãä","a"),("éèêë","e"),("íìîï","i"),("óòôõö","o"),("úùûü","u"),("ç","c")]:
        for ch in a: s = s.replace(ch,b)
    return re.sub(r"[^a-z0-9]+","-",s).strip("-")

def md_to_html(md):
    lines = md.strip().splitlines(); out=[]; i=0; toc=[]
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip(): i+=1; continue
        if line.startswith("|") and i+1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i+1].strip()):
            head=[c.strip() for c in line.strip().strip("|").split("|")]; i+=2; rows=[]
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i+=1
            out.append('<div class="table-wrap"><table><thead><tr>'+''.join(f"<th>{inline(c)}</th>" for c in head)+"</tr></thead><tbody>")
            for r in rows: out.append("<tr>"+''.join(f"<td>{inline(c)}</td>" for c in r)+"</tr>")
            out.append("</tbody></table></div>"); continue
        m=re.match(r"^(#{2,4})\s+(.*)$",line)
        if m:
            level=len(m.group(1)); text=m.group(2).strip(); sid=slugify(text)
            if level==2: toc.append((sid,text))
            out.append(f'<h{level} id="{sid}">{inline(text)}</h{level}>'); i+=1; continue
        if re.match(r"^(-{3,}|\*{3,})$",line.strip()): out.append("<hr>"); i+=1; continue
        if line.lstrip().startswith(">"):
            buf=[]
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                buf.append(lines[i].lstrip()[1:].strip()); i+=1
            out.append("<blockquote><p>"+inline(" ".join(buf))+"</p></blockquote>"); continue
        if re.match(r"^\s*[-*]\s+",line):
            items=[]
            while i < len(lines) and re.match(r"^\s*[-*]\s+",lines[i]):
                items.append(re.sub(r"^\s*[-*]\s+","",lines[i]).strip()); i+=1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip() and not re.match(r"^\s*[-*]\s+",lines[i]):
                    items[-1]+=" "+lines[i].strip(); i+=1
            out.append("<ul>"+''.join(f"<li>{inline(x)}</li>" for x in items)+"</ul>"); continue
        if re.match(r"^\s*\d+[.)]\s+",line):
            items=[]
            while i < len(lines) and re.match(r"^\s*\d+[.)]\s+",lines[i]):
                items.append(re.sub(r"^\s*\d+[.)]\s+","",lines[i]).strip()); i+=1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip() and not re.match(r"^\s*\d+[.)]\s+",lines[i]):
                    items[-1]+=" "+lines[i].strip(); i+=1
            out.append("<ol>"+''.join(f"<li>{inline(x)}</li>" for x in items)+"</ol>"); continue
        buf=[line.strip()]; i+=1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{2,4}\s+|\s*[-*]\s+|\s*\d+[.)]\s+|>|\|)",lines[i]):
            buf.append(lines[i].strip()); i+=1
        out.append("<p>"+inline(" ".join(buf))+"</p>")
    return "\n".join(out), toc

def parse_article(path):
    raw=path.read_text(encoding="utf-8")
    m=re.match(r"^---\n(.*?)\n---\n(.*)$",raw,re.S)
    meta={}
    for line in m.group(1).splitlines():
        if ":" in line:
            k,v=line.split(":",1); meta[k.strip()]=v.strip()
    body=m.group(2).strip(); body_html,toc=md_to_html(body)
    words=len(re.findall(r"\S+",re.sub(r"[#>*|`-]"," ",body)))
    meta.update({"body":body,"html":body_html,"toc":toc,"words":words,"minutes":max(3,round(words/190))})
    meta["url"]=f"/artigos/{meta['slug']}/"; meta["canonical"]=BASE+meta["url"]
    return meta

ARTICLES=sorted([parse_article(p) for p in SRC.glob("*.md")],key=lambda a:(a["date"],a["title"]),reverse=True)
for a in ARTICLES:
    a["cat_slug"],a["cat_label"],a["cat_desc"]=CATS[a["category"]]

def fmt_date(iso):
    y,m,d=map(int,iso.split("-")); months=["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"]
    return f"{d} de {months[m-1]}. de {y}"

def header(title,description,path,schema=None,og_type="website"):
    canonical=BASE+path
    schema_html=f'<script type="application/ld+json">{json.dumps(schema,ensure_ascii=False)}</script>' if schema else ""
    return f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="author" content="{AUTHOR}">
<meta property="og:locale" content="pt_BR">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{SITE}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE}/assets/og-benson.svg">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{BASE}/assets/og-benson.svg">
<meta name="theme-color" content="#07182b">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="alternate" type="application/rss+xml" title="{SITE}" href="/feed.xml">
<link rel="stylesheet" href="/assets/style.css">
<meta name="google-site-verification" content="8RJcnlBGUveygVwThUkRKqtcKP9PgGwyFahdY1LB8bw">
<script async src="https://www.googletagmanager.com/gtag/js?id=G-S63VS7ZDEJ"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-S63VS7ZDEJ');</script>
<meta name="google-adsense-account" content="ca-pub-3387933603970338">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3387933603970338" crossorigin="anonymous"></script>
{schema_html}
</head>
<body>
<a class="skip" href="#conteudo">Pular para o conteúdo</a>
<header class="site-header"><div class="wrap header-inner">
<a class="brand" href="/" aria-label="{SITE} - início"><span class="brand-mark" aria-hidden="true">B</span><span><strong>Benson</strong><small>Negócios &amp; IA</small></span></a>
<nav aria-label="Navegação principal"><a href="/artigos/">Artigos</a><a href="/categorias/financas/">Finanças</a><a href="/categorias/negocios/">Negócios</a><a href="/categorias/inteligencia-artificial/">IA</a><a href="/categorias/seguranca-digital/">Segurança</a><a href="/ferramentas/">Ferramentas</a><a href="/sobre/">Sobre</a></nav>
</div></header>
<main id="conteudo">'''

def footer():
    return f'''</main>
<footer class="site-footer"><div class="wrap footer-grid">
<div><a class="brand footer-brand" href="/"><span class="brand-mark" aria-hidden="true">B</span><span><strong>Benson</strong><small>Negócios &amp; IA</small></span></a>
<p>Finanças, negócios e inteligência artificial explicados de forma prática, com fontes, exemplos e responsabilidade.</p>
<p><a href="https://www.youtube.com/@BensonNegociosIA" target="_blank" rel="noopener noreferrer">YouTube</a> · <a href="https://www.tiktok.com/@bensonnegociosia" target="_blank" rel="noopener noreferrer">TikTok</a> · <a href="https://www.instagram.com/matheusbenson3/" target="_blank" rel="noopener noreferrer">Instagram</a></p></div>
<div><h2>Conteúdo</h2><ul><li><a href="/artigos/">Todos os artigos</a></li><li><a href="/categorias/financas/">Finanças</a></li><li><a href="/categorias/negocios/">Negócios</a></li><li><a href="/categorias/inteligencia-artificial/">Inteligência Artificial</a></li><li><a href="/categorias/seguranca-digital/">Segurança Digital</a></li><li><a href="/ferramentas/">Ferramentas e calculadoras</a></li></ul></div>
<div><h2>Transparência</h2><ul><li><a href="/sobre/">Sobre o autor</a></li><li><a href="/contato/">Contato</a></li><li><a href="/politica-editorial/">Política editorial</a></li><li><a href="/privacidade/">Privacidade e cookies</a></li><li><a href="/termos/">Termos de uso</a></li><li><a href="/aviso-financeiro/">Aviso financeiro</a></li></ul></div>
</div><div class="wrap footer-bottom"><p>© 2026 {SITE}, por {AUTHOR}. Conteúdo educacional; não é recomendação personalizada de investimento, crédito ou negócio.</p></div></footer>
<script src="/assets/app.js" defer></script>
</body></html>'''

def write(path,content):
    p=OUT/path; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(content,encoding="utf-8")

def card(a):
    return f'''<article class="card"><p class="eyebrow"><a href="/categorias/{a['cat_slug']}/">{esc(a['cat_label'])}</a></p>
<h3><a href="{a['url']}">{esc(a['title'])}</a></h3><p>{esc(a['description'])}</p>
<p class="meta"><time datetime="{a['date']}">{fmt_date(a['date'])}</time> · {a['minutes']} min de leitura</p></article>'''

def home():
    featured=[a for a in ARTICLES if a['slug'] in ('pix-parcelado','golpe-voz-clonada-ia','mei-2027')]
    latest=ARTICLES[:9]
    schema={"@context":"https://schema.org","@type":"Blog","name":SITE,"url":BASE+"/","inLanguage":"pt-BR","author":{"@type":"Person","name":AUTHOR,"url":BASE+"/sobre/"},"publisher":{"@type":"Person","name":AUTHOR}}
    cats="".join(f'<article class="card category-card"><h3><a href="/categorias/{slug}/">{label}</a></h3><p>{desc}</p><p class="meta">{sum(1 for a in ARTICLES if a["cat_slug"]==slug)} artigos</p></article>' for slug,label,desc in CATS.values())
    return header(f"{SITE} | Finanças, negócios e IA sem complicação","Artigos práticos sobre finanças pessoais, pequenos negócios, inteligência artificial e segurança digital, com exemplos, fontes oficiais e linguagem simples.","/",schema)+f'''
<section class="hero"><div class="wrap hero-grid"><div>
<p class="eyebrow light">Educação financeira · Pequenos negócios · IA</p>
<h1>Entenda o dinheiro, organize o negócio e use a IA com segurança.</h1>
<p class="lead">Artigos diretos, com contas, exemplos e fontes oficiais, para você decidir melhor antes de parcelar, contratar, precificar ou clicar em um link suspeito.</p>
<p class="actions"><a class="button" href="/artigos/">Ler os artigos</a><a class="button ghost" href="/ferramentas/">Usar as calculadoras</a></p>
</div><aside class="hero-panel" aria-label="Princípios do blog"><h2>Como este blog trabalha</h2><ul>
<li><strong>Conta na tela:</strong> exemplos com valores e premissas claras.</li>
<li><strong>Fonte oficial:</strong> Banco Central, gov.br e órgãos públicos quando o tema exige.</li>
<li><strong>Sem promessa milagrosa:</strong> conteúdo educacional, não recomendação personalizada.</li>
<li><strong>Atualização visível:</strong> data de publicação e revisão em cada artigo.</li></ul></aside></div></section>
<section class="wrap section"><div class="section-head"><div><p class="eyebrow">Comece por aqui</p><h2>Leituras em destaque</h2></div><a href="/artigos/">Ver todos →</a></div>
<div class="grid cards">{''.join(card(a) for a in featured)}</div></section>
<section class="band"><div class="wrap section"><p class="eyebrow">Temas</p><h2>O que você encontra aqui</h2><div class="grid cards">{cats}</div></div></section>
<section class="wrap section"><div class="section-head"><div><p class="eyebrow">Biblioteca</p><h2>Artigos recentes</h2></div><a href="/busca/">Buscar um tema →</a></div>
<div class="grid cards">{''.join(card(a) for a in latest)}</div></section>
<section class="wrap section author-strip"><div class="avatar" aria-hidden="true">MB</div><div><p class="eyebrow">Quem escreve</p><h2>Matheus Benson</h2>
<p>Sou desenvolvedor e fundador da Benson Tecnologia, em Goiânia. Criei o Benson Negócios &amp; IA para traduzir finanças, gestão e tecnologia para a realidade de quem trabalha, vende e precisa fazer o dinheiro render.</p>
<p><a href="/sobre/">Conheça o autor e a política editorial →</a></p></div></section>
'''+footer()

def articles_index():
    return header(f"Todos os artigos | {SITE}","Biblioteca completa de artigos sobre finanças, negócios, inteligência artificial e segurança digital.","/artigos/")+f'''
<section class="wrap page-head"><p class="eyebrow">Biblioteca</p><h1>Todos os artigos</h1>
<p class="lead">{len(ARTICLES)} textos práticos, organizados para você encontrar rápido o que precisa. Use a <a href="/busca/">busca</a> ou navegue pelas categorias.</p></section>
<section class="wrap section"><div class="grid cards">{''.join(card(a) for a in ARTICLES)}</div></section>'''+footer()

def category_page(slug,label,desc):
    items=[a for a in ARTICLES if a['cat_slug']==slug]
    intro={
      'financas':'Aqui, finanças não são tratadas como fórmula mágica. Cada artigo mostra a conta, separa exemplo de regra e aponta onde conferir a informação oficial antes de contratar crédito, parcelar uma compra ou mudar o orçamento.',
      'negocios':'Gestão de pequeno negócio precisa caber na rotina. Os textos desta categoria transformam caixa, preço, impostos e organização em procedimentos simples, com exemplos e alertas sobre prazos e obrigações.',
      'inteligencia-artificial':'Inteligência artificial pode economizar tempo, mas também erra, custa dinheiro e envolve dados pessoais. Esta categoria ajuda a testar ferramentas com critério, revisar resultados e manter uma pessoa responsável pela decisão final.',
      'seguranca-digital':'Golpe bom para o criminoso é golpe rápido para a vítima. Estes artigos mostram como reconhecer pressão, conferir destinatários, proteger contas e agir nos primeiros minutos quando algo dá errado.'}[slug]
    return header(f"{label} | {SITE}",desc,f"/categorias/{slug}/")+f'''
<section class="wrap page-head"><p class="eyebrow">Categoria</p><h1>{label}</h1><p class="lead">{desc}</p><p>{intro}</p></section>
<section class="wrap section"><div class="grid cards">{''.join(card(a) for a in items)}</div></section>'''+footer()

def article_page(a):
    related=[x for x in ARTICLES if x['cat_slug']==a['cat_slug'] and x['slug']!=a['slug']][:3]
    if len(related)<3: related += [x for x in ARTICLES if x not in related and x['slug']!=a['slug']][:3-len(related)]
    toc="".join(f'<li><a href="#{sid}">{esc(text)}</a></li>' for sid,text in a['toc'])
    video=""
    if a.get('video'):
        video=f'''<aside class="video-box"><p class="eyebrow">Vídeo relacionado</p><h2>Prefere assistir?</h2>
<p>Este tema também foi explicado no canal Benson Negócios &amp; IA no YouTube.</p>
<p><a class="button" href="{esc(a['video'])}" target="_blank" rel="noopener noreferrer">Assistir no YouTube</a></p></aside>'''
    schema={"@context":"https://schema.org","@type":"Article","headline":a['title'],"description":a['description'],"inLanguage":"pt-BR",
      "datePublished":a['date'],"dateModified":a.get('updated',a['date']),"mainEntityOfPage":a['canonical'],
      "author":{"@type":"Person","name":AUTHOR,"url":BASE+"/sobre/"},"publisher":{"@type":"Person","name":AUTHOR},
      "articleSection":a['cat_label'],"wordCount":a['words']}
    return header(f"{a['title']} | {SITE}",a['description'],a['url'],schema,"article")+f'''
<article class="wrap article">
<nav class="breadcrumb" aria-label="Você está aqui"><a href="/">Início</a> › <a href="/categorias/{a['cat_slug']}/">{esc(a['cat_label'])}</a> › <span>{esc(a['title'])}</span></nav>
<header class="article-head"><p class="eyebrow"><a href="/categorias/{a['cat_slug']}/">{esc(a['cat_label'])}</a></p>
<h1>{esc(a['title'])}</h1><p class="lead">{esc(a['description'])}</p>
<p class="meta">Por <a href="/sobre/">{AUTHOR}</a> · Publicado em <time datetime="{a['date']}">{fmt_date(a['date'])}</time> · Atualizado em <time datetime="{a.get('updated',a['date'])}">{fmt_date(a.get('updated',a['date']))}</time> · {a['minutes']} min de leitura</p></header>
<div class="article-grid"><div class="article-body">{a['html']}
<aside class="notice"><strong>Conteúdo educacional.</strong> Este artigo ajuda você a entender o tema e fazer perguntas melhores. Ele não substitui orientação profissional personalizada nem a conferência das condições atuais em fontes oficiais. Veja o <a href="/aviso-financeiro/">aviso financeiro</a> e a <a href="/politica-editorial/">política editorial</a>.</aside>
{video}
<section class="author-box"><div class="avatar" aria-hidden="true">MB</div><div><h2>Sobre o autor</h2>
<p><strong>{AUTHOR}</strong> é desenvolvedor, fundador da Benson Tecnologia e criador do canal Benson Negócios &amp; IA. Escreve sobre finanças, gestão e tecnologia para pessoas e pequenos negócios.</p>
<p><a href="/sobre/">Mais sobre o autor →</a></p></div></section>
</div><aside class="toc" aria-label="Neste artigo"><h2>Neste artigo</h2><ol>{toc}</ol>
<div class="toc-tools"><h2>Ferramentas</h2><p><a href="/ferramentas/">Calculadoras gratuitas →</a></p><p><a href="/busca/">Buscar outro tema →</a></p></div></aside></div>
<section class="related"><h2>Continue lendo</h2><div class="grid cards">{''.join(card(x) for x in related)}</div></section>
</article>'''+footer()

def simple_page(path,title,description,body):
    return header(f"{title} | {SITE}",description,path)+f'''
<section class="wrap article narrow"><header class="article-head"><h1>{esc(title)}</h1><p class="lead">{esc(description)}</p>
<p class="meta">Última atualização: <time datetime="{TODAY}">{fmt_date(TODAY)}</time></p></header>
<div class="article-body">{body}</div></section>'''+footer()

PAGES = {
"sobre": ("Sobre o autor","Quem escreve o Benson Negócios & IA, por que o blog existe e como o conteúdo é produzido.",'''
<p>Meu nome é <strong>Matheus Benson</strong>. Sou desenvolvedor, fundador da Benson Tecnologia, em Goiânia (GO), e criador do canal <strong>Benson Negócios &amp; IA</strong> no YouTube e no TikTok.</p>
<p>Criei este blog porque muita decisão financeira e de gestão é tomada no impulso: a parcela parece pequena, o preço foi copiado do concorrente, o caixa “deve fechar” no fim do mês, a ferramenta de IA promete resolver tudo. Meu trabalho aqui é desacelerar essa decisão por alguns minutos, mostrar a conta e indicar onde conferir a regra oficial.</p>
<h2>O que você encontra aqui</h2>
<ul><li><strong>Finanças pessoais:</strong> orçamento, crédito, juros, reserva e proteção contra decisões caras.</li>
<li><strong>Pequenos negócios:</strong> MEI, fluxo de caixa, precificação e organização entre pessoa física e empresa.</li>
<li><strong>Inteligência artificial:</strong> usos práticos, limites, custos, privacidade e revisão humana.</li>
<li><strong>Segurança digital:</strong> golpes com Pix, voz clonada, senhas e proteção de contas.</li></ul>
<h2>Como produzo o conteúdo</h2>
<p>Parto de dúvidas reais de quem trabalha e empreende, confiro regras e números em fontes oficiais quando o tema exige, rotulo exemplos hipotéticos e reviso as contas antes de publicar. Ferramentas de inteligência artificial podem ajudar em pesquisa, organização e revisão, mas a responsabilidade pelo texto final é minha. Os detalhes estão na <a href="/politica-editorial/">política editorial</a>.</p>
<h2>Limites importantes</h2>
<p>Não sou consultor de investimentos, contador ou advogado, e este blog não faz recomendação personalizada. Para decisões relevantes, confira seu contrato, seu extrato e as fontes oficiais citadas; quando necessário, procure um profissional habilitado.</p>
<h2>Onde me encontrar</h2>
<ul><li><a href="https://www.youtube.com/@BensonNegociosIA" target="_blank" rel="noopener noreferrer">YouTube: @BensonNegociosIA</a></li>
<li><a href="https://www.tiktok.com/@bensonnegociosia" target="_blank" rel="noopener noreferrer">TikTok: @bensonnegociosia</a></li>
<li><a href="https://www.instagram.com/matheusbenson3/" target="_blank" rel="noopener noreferrer">Instagram: @matheusbenson3</a></li></ul>
<p>Para correções, sugestões de pauta e dúvidas sobre o conteúdo, use a página de <a href="/contato/">contato</a>.</p>'''),
"contato": ("Contato","Canais oficiais para falar com o Benson Negócios & IA, enviar correções e sugerir temas.",'''
<p>Você pode falar comigo pelos canais oficiais do projeto:</p>
<ul><li><a href="https://www.youtube.com/@BensonNegociosIA" target="_blank" rel="noopener noreferrer">YouTube: @BensonNegociosIA</a> — comentários nos vídeos e aba Comunidade, quando disponível.</li>
<li><a href="https://www.tiktok.com/@bensonnegociosia" target="_blank" rel="noopener noreferrer">TikTok: @bensonnegociosia</a></li>
<li><a href="https://www.instagram.com/matheusbenson3/" target="_blank" rel="noopener noreferrer">Instagram: @matheusbenson3</a> — mensagens diretas.</li></ul>
<h2>Correções</h2>
<p>Se encontrar um erro de conta, link quebrado ou informação desatualizada, envie o endereço da página, o trecho e, se tiver, a fonte oficial que mostra a informação correta. Correções relevantes são registradas com nova data de atualização no artigo.</p>
<h2>Sugestões de pauta</h2>
<p>Temas ligados a finanças do dia a dia, MEI, pequenos negócios, IA e golpes digitais são bem-vindos. Descreva a dúvida de forma geral, sem enviar senhas, documentos, dados bancários ou informações pessoais sensíveis.</p>
<h2>O que não consigo fazer por aqui</h2>
<p>Não analiso contratos, extratos ou dívidas individuais e não faço recomendação personalizada de investimento, crédito ou negócio. Em caso de golpe em andamento, procure imediatamente seu banco pelos canais oficiais e, se necessário, a polícia.</p>'''),
"privacidade": ("Privacidade e cookies","Como este site trata dados, cookies, publicidade, links externos e seus direitos pela LGPD.",'''
<h2>Quem é responsável por este site</h2>
<p>O Benson Negócios &amp; IA é mantido por Matheus Benson. Dúvidas sobre privacidade podem ser enviadas pelos canais listados na página de <a href="/contato/">contato</a>.</p>
<h2>Dados que este site coleta diretamente</h2>
<p>Este é um site estático hospedado no GitHub Pages. Ele não possui cadastro de usuários, formulário próprio nem comentários próprios. As calculadoras da página de ferramentas funcionam no seu navegador e os valores digitados não são enviados para este site.</p>
<p>Como qualquer hospedagem, o GitHub pode registrar dados técnicos de acesso, como endereço IP, data, hora, página solicitada e informações do navegador, para segurança e funcionamento do serviço, conforme as políticas do GitHub.</p>
<h2>Métricas de audiência</h2>
<p>Este site usa o Google Analytics 4 para medir visitas de forma agregada: páginas acessadas, origem do acesso (busca, redes sociais, links), tipo de dispositivo e tempo de leitura. O Google pode usar cookies e identificadores para essa medição, conforme as políticas do Google. Você pode bloquear cookies no navegador ou usar a extensão oficial de desativação do Google Analytics.</p>
<h2>Cookies e publicidade</h2>
<p>Este site pode exibir anúncios do Google AdSense. Quando a publicidade estiver ativa, o Google e seus parceiros poderão usar cookies e tecnologias semelhantes para exibir, limitar, medir e, conforme suas escolhas e a legislação aplicável, personalizar anúncios com base em visitas a este e a outros sites.</p>
<ul><li>Você pode gerenciar a personalização de anúncios do Google em <a href="https://adssettings.google.com/" target="_blank" rel="noopener noreferrer">Configurações de anúncios do Google</a>.</li>
<li>Você pode bloquear ou apagar cookies nas configurações do seu navegador; isso pode afetar recursos de sites que dependem deles.</li>
<li>Para visitantes de regiões que exigem consentimento prévio para cookies publicitários, como Espaço Econômico Europeu, Reino Unido e Suíça, os anúncios personalizados só devem ser exibidos após o consentimento coletado por ferramenta certificada pelo Google, configurada na conta do AdSense.</li></ul>
<h2>Links e serviços externos</h2>
<p>Artigos podem linkar para YouTube, TikTok, Instagram, Banco Central, gov.br e outros sites. Ao abrir um link externo, passam a valer a política de privacidade e os termos daquele serviço. Este site não controla o tratamento de dados feito por terceiros.</p>
<h2>Seus direitos</h2>
<p>Nos termos da Lei Geral de Proteção de Dados Pessoais (LGPD), você pode solicitar informações sobre tratamento de dados pessoais sob responsabilidade do mantenedor, bem como correção ou eliminação quando aplicável, pelos canais de <a href="/contato/">contato</a>. Como este site não mantém cadastro de leitores, muitos pedidos podem depender dos dados tratados diretamente por GitHub, Google ou redes sociais.</p>
<h2>Crianças e adolescentes</h2>
<p>O conteúdo é educacional e voltado principalmente a adultos. Não coletamos intencionalmente dados pessoais de crianças por meio deste site.</p>
<h2>Alterações</h2>
<p>Esta política pode ser atualizada quando o site passar a usar novos serviços, como publicidade, métricas ou formulários. A data no topo indica a versão vigente.</p>'''),
"termos": ("Termos de uso","Regras de uso do conteúdo, limites de responsabilidade e propriedade intelectual.",'''
<h2>Uso do conteúdo</h2>
<p>Os artigos, calculadoras e materiais deste site são oferecidos para fins educacionais e informativos. Você pode ler, compartilhar links e citar trechos curtos com crédito e link para a página original. A reprodução integral ou comercial depende de autorização prévia do autor.</p>
<h2>Precisão e atualização</h2>
<p>Trabalhamos para conferir contas, regras e fontes, mas leis, taxas, prazos e condições de produtos mudam. Antes de contratar, pagar, declarar ou investir, confirme a informação atual na fonte oficial e nos documentos do seu caso.</p>
<h2>Sem recomendação personalizada</h2>
<p>Nenhum conteúdo deste site constitui recomendação individual de investimento, crédito, contabilidade, advocacia ou gestão. Decisões financeiras e empresariais envolvem riscos e devem considerar sua renda, dívidas, contratos, impostos e objetivos.</p>
<h2>Ferramentas e calculadoras</h2>
<p>As calculadoras usam fórmulas simplificadas e os valores que você digita. Resultados são estimativas educacionais e podem diferir de simulações bancárias, que incluem impostos, seguros, tarifas e regras contratuais.</p>
<h2>Links externos e publicidade</h2>
<p>Links externos são fornecidos para referência e não significam endosso de todos os produtos ou opiniões dos sites de destino. Anúncios exibidos por redes de publicidade são identificados pela própria rede e não representam recomendação do autor.</p>
<h2>Disponibilidade</h2>
<p>O site pode ficar temporariamente indisponível por manutenção ou falha da hospedagem. Podemos corrigir, atualizar ou remover conteúdo quando necessário para manter a qualidade e a segurança.</p>'''),
"politica-editorial": ("Política editorial","Como escolhemos temas, conferimos fontes, usamos IA, tratamos publicidade e corrigimos erros.",'''
<h2>Missão</h2>
<p>Explicar finanças, negócios, inteligência artificial e segurança digital em linguagem simples, com exemplos e responsabilidade, para ajudar o leitor a fazer perguntas melhores antes de decidir.</p>
<h2>Escolha de temas</h2>
<p>Priorizamos problemas frequentes e custosos: juros escondidos, contas de janeiro, caixa apertado, preço mal calculado, golpes digitais e promessas exageradas de tecnologia. Temas de tendência só entram quando têm utilidade prática e fonte verificável.</p>
<h2>Fontes e conferência</h2>
<ul><li>Regras, prazos e direitos são conferidos preferencialmente em fontes oficiais, como Banco Central, Receita Federal, gov.br, IBGE e órgãos de defesa do consumidor.</li>
<li>Números de pesquisas são publicados com instituição, período e definição, porque estatísticas mudam e recortes diferentes contam histórias diferentes.</li>
<li>Exemplos com valores são rotulados como hipotéticos ou ilustrativos quando não representam uma oferta real.</li>
<li>Links de fontes ficam no fim dos artigos para o leitor conferir por conta própria.</li></ul>
<h2>Uso de inteligência artificial</h2>
<p>Ferramentas de IA podem apoiar pesquisa, estruturação, revisão e produção de vídeos do canal. Isso não transfere a responsabilidade: contas, afirmações e recomendações gerais precisam ser revisadas por uma pessoa antes da publicação. Não publicamos texto gerado em massa sem edição, nem inventamos depoimentos, resultados ou credenciais.</p>
<h2>Publicidade e conflitos de interesse</h2>
<p>O site pode exibir anúncios de redes como o Google AdSense. Anúncios não determinam a conclusão dos artigos. Se algum conteúdo futuro tiver patrocínio, link de afiliado ou relação comercial relevante, isso será identificado de forma clara na própria página.</p>
<h2>Correções</h2>
<p>Erros relevantes são corrigidos no artigo e a data de atualização é alterada. Se a correção mudar a conclusão, o texto deve deixar isso explícito. Leitores podem enviar correções pela página de <a href="/contato/">contato</a>.</p>
<h2>Atualização</h2>
<p>Artigos sobre impostos, crédito, benefícios e regras digitais são revisados quando uma mudança oficial relevante é identificada. A data de atualização aparece no topo de cada texto.</p>'''),
"aviso-financeiro": ("Aviso financeiro","Limites do conteúdo educacional sobre dinheiro, crédito, impostos e negócios.",'''
<p>O Benson Negócios &amp; IA publica <strong>conteúdo educacional</strong>. Nossos artigos e calculadoras ajudam a entender conceitos, comparar cenários e preparar perguntas, mas não conhecem sua renda, dívidas, contratos, impostos, perfil de risco ou objetivos.</p>
<h2>Antes de decidir</h2>
<ul><li>Confira taxas, custo efetivo total, impostos, tarifas e condições no contrato e na simulação oficial.</li>
<li>Confirme prazos e obrigações tributárias nos canais oficiais da Receita Federal e do gov.br.</li>
<li>Considere o impacto de uma parcela no orçamento inteiro, não apenas se ela “cabe” neste mês.</li>
<li>Desconfie de promessa de ganho rápido, “limpar nome” imediato ou crédito garantido sem análise.</li></ul>
<h2>Quando procurar um profissional</h2>
<p>Procure contador para obrigações fiscais e societárias, advogado para contratos e disputas, e profissional financeiro habilitado para planejamento ou investimento personalizado. Em endividamento grave, busque também os canais oficiais de renegociação e defesa do consumidor.</p>
<p>Exemplos numéricos deste site são ilustrativos, salvo quando uma fonte e um período são citados explicitamente. Resultados passados ou médias de mercado não garantem resultado futuro.</p>'''),
}

def tools_page():
    body='''<section class="wrap page-head"><p class="eyebrow">Ferramentas gratuitas</p><h1>Calculadoras para decidir com a conta na tela</h1>
<p class="lead">Os cálculos acontecem no seu navegador. Nenhum valor digitado é enviado para este site. Resultados são estimativas educacionais.</p></section>
<section class="wrap section tool-grid">
<article class="tool" id="pix"><h2>Pix parcelado ou empréstimo</h2>
<p>Compare o valor à vista com o total parcelado usando a taxa mensal da simulação.</p>
<label>Valor da compra (R$) <input id="pix-valor" type="number" min="0" step="0.01" value="1200"></label>
<label>Número de parcelas <input id="pix-parcelas" type="number" min="1" max="60" step="1" value="12"></label>
<label>Taxa de juros ao mês (%) <input id="pix-taxa" type="number" min="0" step="0.01" value="4"></label>
<button class="button" type="button" data-calc="pix">Calcular</button><p class="result" id="pix-result" aria-live="polite"></p>
<p><a href="/artigos/pix-parcelado/">Entenda quando o Pix parcelado vira armadilha →</a></p></article>
<article class="tool" id="orcamento"><h2>Orçamento 50-30-20</h2>
<p>Veja uma referência inicial para dividir a renda mensal entre necessidades, desejos e futuro.</p>
<label>Renda mensal líquida (R$) <input id="orc-renda" type="number" min="0" step="0.01" value="3000"></label>
<button class="button" type="button" data-calc="orcamento">Calcular</button><p class="result" id="orc-result" aria-live="polite"></p>
<p><a href="/artigos/regra-50-30-20/">Como adaptar a regra à sua realidade →</a></p></article>
<article class="tool" id="reserva"><h2>Reserva de emergência</h2>
<p>Estime a meta e quanto tempo leva para alcançá-la com um aporte mensal, sem considerar rendimentos.</p>
<label>Gasto mensal essencial (R$) <input id="res-gasto" type="number" min="0" step="0.01" value="2500"></label>
<label>Meses de reserva <input id="res-meses" type="number" min="1" max="24" step="1" value="6"></label>
<label>Já guardado (R$) <input id="res-guardado" type="number" min="0" step="0.01" value="1000"></label>
<label>Aporte mensal (R$) <input id="res-aporte" type="number" min="0" step="0.01" value="300"></label>
<button class="button" type="button" data-calc="reserva">Calcular</button><p class="result" id="res-result" aria-live="polite"></p>
<p><a href="/artigos/reserva-de-emergencia/">Como montar sua reserva mesmo com pouco →</a></p></article>
</section>'''
    return header(f"Ferramentas e calculadoras | {SITE}","Calculadoras gratuitas de Pix parcelado, orçamento 50-30-20 e reserva de emergência, com explicação e sem coleta de dados.","/ferramentas/")+body+footer()

def search_page():
    body='''<section class="wrap page-head"><p class="eyebrow">Busca</p><h1>Buscar no blog</h1>
<p class="lead">Digite um tema, como Pix, MEI, cartão, IA ou golpe.</p>
<label class="search-label">Termo de busca <input id="search-input" type="search" placeholder="Ex.: fluxo de caixa" autocomplete="off"></label></section>
<section class="wrap section"><div id="search-results" class="grid cards" aria-live="polite"></div></section>'''
    return header(f"Buscar | {SITE}","Busque artigos do Benson Negócios & IA por tema.","/busca/")+body+footer()

CSS = r'''
:root{--navy:#07182b;--navy2:#0b2745;--teal:#0e9f8a;--teal-dark:#087763;--amber:#f4b942;--ink:#17212b;--muted:#5b6b7a;--line:#dbe4ec;--bg:#f6f8fa;--card:#fff;--radius:18px}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:var(--ink);background:var(--bg);line-height:1.65}
a{color:var(--teal-dark);text-underline-offset:3px}a:hover{color:var(--navy)}img,svg{max-width:100%}
.wrap{width:min(1120px,calc(100% - 40px));margin-inline:auto}.skip{position:absolute;left:-9999px}.skip:focus{left:16px;top:16px;background:#fff;padding:10px;z-index:10}
.site-header{background:var(--navy);color:#fff;position:sticky;top:0;z-index:5;box-shadow:0 4px 24px rgb(0 0 0/.16)}
.header-inner{display:flex;align-items:center;justify-content:space-between;gap:28px;padding:14px 0}
.brand{display:flex;align-items:center;gap:11px;color:#fff;text-decoration:none;line-height:1.05}.brand strong{font-size:1.25rem;letter-spacing:.02em}.brand small{display:block;color:#b9d6e8;font-size:.78rem;margin-top:3px}
.brand-mark{display:grid;place-items:center;width:44px;height:44px;border-radius:13px;background:linear-gradient(145deg,var(--teal),#17c3a5);color:#fff;font-weight:900;font-size:1.45rem;box-shadow:inset 0 -8px 18px rgb(0 0 0/.18)}
nav{display:flex;flex-wrap:wrap;gap:8px 18px;justify-content:flex-end}nav a{color:#e7f1f8;text-decoration:none;font-weight:650;font-size:.95rem}nav a:hover{color:var(--amber)}
.hero{background:radial-gradient(circle at 85% 15%,rgb(14 159 138/.45),transparent 34%),linear-gradient(135deg,var(--navy),var(--navy2));color:#fff;padding:72px 0 64px}
.hero-grid{display:grid;grid-template-columns:1.45fr .85fr;gap:48px;align-items:center}.hero h1{font-size:clamp(2.25rem,5vw,4.15rem);line-height:1.04;margin:.25rem 0 1rem;letter-spacing:-.035em}
.lead{font-size:1.18rem;color:#405264}.hero .lead{color:#d7e6f1;max-width:720px}.eyebrow{text-transform:uppercase;letter-spacing:.13em;font-size:.76rem;font-weight:850;color:var(--teal-dark);margin:0 0 .55rem}.eyebrow.light{color:var(--amber)}.eyebrow a{text-decoration:none}
.hero-panel{background:rgb(255 255 255/.08);border:1px solid rgb(255 255 255/.18);border-radius:var(--radius);padding:26px;backdrop-filter:blur(8px)}.hero-panel h2{margin-top:0}.hero-panel li{margin:.7rem 0}
.actions{display:flex;flex-wrap:wrap;gap:12px;margin-top:28px}.button{display:inline-block;background:var(--teal);color:#fff!important;text-decoration:none;font-weight:800;padding:12px 20px;border-radius:999px;border:2px solid var(--teal);cursor:pointer;font:inherit}.button:hover{background:var(--teal-dark)}.button.ghost{background:transparent;border-color:#9fc3d9}
.section{padding:54px 0}.section-head{display:flex;justify-content:space-between;align-items:end;gap:20px;margin-bottom:22px}.section h2,.page-head h1{letter-spacing:-.025em}.section h2{font-size:2rem;margin:.2rem 0}.band{background:#eaf2f5}
.grid{display:grid;gap:20px}.cards{grid-template-columns:repeat(3,1fr)}.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:24px;box-shadow:0 8px 28px rgb(7 24 43/.05);display:flex;flex-direction:column}.card h3{font-size:1.22rem;line-height:1.3;margin:.2rem 0 .65rem}.card h3 a{color:var(--navy);text-decoration:none}.card h3 a:hover{color:var(--teal-dark);text-decoration:underline}.card p{margin:.35rem 0}.card .meta{margin-top:auto;padding-top:14px}.meta{color:var(--muted);font-size:.92rem}
.page-head{padding:58px 0 8px;max-width:820px}.page-head h1{font-size:clamp(2.2rem,5vw,3.6rem);line-height:1.08;margin:.2rem 0 1rem}
.author-strip{display:grid;grid-template-columns:96px 1fr;gap:28px;align-items:center}.avatar{display:grid;place-items:center;width:96px;height:96px;border-radius:50%;background:linear-gradient(145deg,var(--navy2),var(--teal));color:#fff;font-size:2rem;font-weight:900}
.article{padding:42px 0 64px}.article.narrow{max-width:820px}.breadcrumb{color:var(--muted);font-size:.92rem;margin-bottom:30px}.article-head{max-width:860px}.article-head h1{font-size:clamp(2.15rem,5vw,3.7rem);line-height:1.08;letter-spacing:-.035em;color:var(--navy);margin:.25rem 0 1rem}
.article-grid{display:grid;grid-template-columns:minmax(0,760px) 280px;gap:48px;align-items:start;margin-top:34px}.article-body{font-size:1.075rem}.article-body h2{font-size:1.75rem;line-height:1.2;color:var(--navy);margin:2.3rem 0 .8rem;scroll-margin-top:110px}.article-body h3{font-size:1.3rem;color:var(--navy);margin:1.8rem 0 .6rem}.article-body li{margin:.45rem 0}blockquote{border-left:5px solid var(--amber);background:#fff8e8;margin:1.6rem 0;padding:18px 22px;border-radius:0 14px 14px 0}
.table-wrap{overflow-x:auto;margin:1.5rem 0;border:1px solid var(--line);border-radius:14px;background:#fff}table{border-collapse:collapse;width:100%;min-width:520px}th,td{text-align:left;padding:12px 14px;border-bottom:1px solid var(--line)}th{background:#eaf2f5;color:var(--navy)}tr:last-child td{border-bottom:0}
.toc{position:sticky;top:104px;background:#fff;border:1px solid var(--line);border-radius:var(--radius);padding:22px}.toc h2{font-size:1rem;margin:.2rem 0 .8rem}.toc ol{padding-left:1.25rem}.toc li{margin:.5rem 0}.toc-tools{border-top:1px solid var(--line);margin-top:18px;padding-top:8px}
.notice,.video-box{background:#eef8f5;border:1px solid #bfe4da;border-radius:var(--radius);padding:22px;margin:2rem 0}.author-box{display:grid;grid-template-columns:76px 1fr;gap:20px;align-items:center;background:#fff;border:1px solid var(--line);border-radius:var(--radius);padding:24px;margin-top:2rem}.author-box .avatar{width:76px;height:76px;font-size:1.45rem}.author-box h2{margin-top:0}.related{margin-top:56px}
.tool-grid{grid-template-columns:repeat(3,1fr);display:grid;gap:20px}.tool{background:#fff;border:1px solid var(--line);border-radius:var(--radius);padding:26px}.tool label,.search-label{display:block;font-weight:700;margin:16px 0}.tool input,.search-label input{display:block;width:100%;margin-top:7px;padding:12px 14px;border:1px solid #b9c9d6;border-radius:12px;font:inherit;background:#fff}.result{font-weight:750;color:var(--navy);background:#eef8f5;border-radius:12px;padding:0}.result:not(:empty){padding:14px}
.site-footer{background:var(--navy);color:#d7e6f1;margin-top:30px}.footer-grid{display:grid;grid-template-columns:1.4fr 1fr 1fr;gap:42px;padding:52px 0 34px}.site-footer h2{color:#fff;font-size:1rem}.site-footer ul{list-style:none;padding:0}.site-footer li{margin:.55rem 0}.site-footer a{color:#d7e6f1}.footer-bottom{border-top:1px solid rgb(255 255 255/.16);padding:18px 0 26px;color:#a9bfd1;font-size:.92rem}
@media(max-width:900px){.header-inner{align-items:flex-start;flex-direction:column}.header-inner nav{justify-content:flex-start}.hero-grid,.article-grid{grid-template-columns:1fr}.toc{position:static;order:-1}.cards,.tool-grid{grid-template-columns:repeat(2,1fr)}.footer-grid{grid-template-columns:1fr 1fr}}
@media(max-width:620px){.wrap{width:min(100% - 28px,1120px)}.cards,.tool-grid,.footer-grid{grid-template-columns:1fr}.hero{padding:48px 0}.author-strip{grid-template-columns:1fr}.section{padding:40px 0}.header-inner nav{gap:7px 13px}nav a{font-size:.9rem}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
'''

JS = r'''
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
'''

FAVICON='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="15" fill="#07182b"/><path d="M20 14h17c8 0 13 4 13 10 0 4-2 7-6 9 5 2 8 5 8 10 0 7-6 11-15 11H20z" fill="#0e9f8a"/><path d="M29 22v9h7c3 0 5-2 5-4s-2-5-5-5zm0 16v9h8c4 0 6-2 6-5s-2-4-6-4z" fill="#fff"/></svg>'''
OG='''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#07182b"/><stop offset="1" stop-color="#0b3b4d"/></linearGradient></defs><rect width="1200" height="630" fill="url(#g)"/><circle cx="1040" cy="80" r="260" fill="#0e9f8a" opacity=".28"/><rect x="80" y="76" width="92" height="92" rx="24" fill="#0e9f8a"/><text x="126" y="142" text-anchor="middle" font-family="Arial,sans-serif" font-size="62" font-weight="700" fill="#fff">B</text><text x="80" y="282" font-family="Arial,sans-serif" font-size="76" font-weight="700" fill="#fff">Benson Negócios &amp; IA</text><text x="82" y="365" font-family="Arial,sans-serif" font-size="38" fill="#cfe3ef">Finanças, negócios e IA sem complicação</text><rect x="82" y="430" width="180" height="10" rx="5" fill="#f4b942"/></svg>'''

def main():
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    write("index.html",home()); write("artigos/index.html",articles_index())
    for slug,label,desc in CATS.values(): write(f"categorias/{slug}/index.html",category_page(slug,label,desc))
    for a in ARTICLES: write(f"artigos/{a['slug']}/index.html",article_page(a))
    for slug,(title,desc,body) in PAGES.items(): write(f"{slug}/index.html",simple_page(f"/{slug}/",title,desc,body))
    write("ferramentas/index.html",tools_page()); write("busca/index.html",search_page())
    write("404.html",header(f"Página não encontrada | {SITE}","A página solicitada não foi encontrada.","/404.html")+'''
<section class="wrap page-head"><p class="eyebrow">Erro 404</p><h1>Esta página não foi encontrada</h1>
<p class="lead">O endereço pode ter mudado ou sido digitado com erro.</p>
<p class="actions"><a class="button" href="/">Voltar ao início</a><a class="button ghost" href="/busca/" style="color:#087763!important;border-color:#087763">Buscar um artigo</a></p></section>'''+footer())
    write("assets/style.css",CSS); write("assets/app.js",JS); write("assets/favicon.svg",FAVICON); write("assets/og-benson.svg",OG)
    write("assets/search-index.json",json.dumps([{"title":a['title'],"description":a['description'],"category":a['cat_label'],"tags":a.get('tags',''),"url":a['url']} for a in ARTICLES],ensure_ascii=False,indent=2))
    write("manifest.webmanifest",json.dumps({"name":SITE,"short_name":"Benson IA","lang":"pt-BR","start_url":"/","display":"standalone","background_color":"#07182b","theme_color":"#07182b","icons":[{"src":"/assets/favicon.svg","sizes":"any","type":"image/svg+xml"}]},ensure_ascii=False,indent=2))
    write("robots.txt",f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
    write("ads.txt","google.com, pub-3387933603970338, DIRECT, f08c47fec0942fa0\n")
    urls=["/","/artigos/","/ferramentas/","/busca/"]+[f"/categorias/{s}/" for s,_,_ in CATS.values()]+[a['url'] for a in ARTICLES]+[f"/{s}/" for s in PAGES]
    sitemap='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for u in urls: sitemap+=f"  <url><loc>{BASE}{u}</loc><lastmod>{TODAY}</lastmod></url>\n"
    write("sitemap.xml",sitemap+"</urlset>\n")
    items=""
    for a in ARTICLES:
        items+=f"<item><title>{xml_escape(a['title'])}</title><link>{a['canonical']}</link><guid>{a['canonical']}</guid><pubDate>{a['date']}T12:00:00-03:00</pubDate><description>{xml_escape(a['description'])}</description></item>\n"
    write("feed.xml",f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>{xml_escape(SITE)}</title><link>{BASE}/</link><description>Finanças, negócios e IA sem complicação</description><language>pt-BR</language>{items}</channel></rss>
''')
    # Fontes editáveis dentro do repositório, para manutenção futura.
    for p in SRC.glob("*.md"): write(f"fonte/artigos/{p.name}",p.read_text(encoding="utf-8"))
    write("build.py",Path(__file__).read_text(encoding="utf-8"))
    write("README.md",f'''# {SITE}

Blog educacional de {AUTHOR} sobre finanças, negócios, inteligência artificial e segurança digital.

- Site: {BASE}/
- Artigos-fonte: `fonte/artigos/`
- Gerador: `build.py` (gera a pasta `site/` localmente; os arquivos publicados ficam na raiz deste repositório)

## Publicação

Este é o repositório de usuário do GitHub Pages. A branch `main`, na raiz, publica o site em `{BASE}/`.

## AdSense

Antes de solicitar revisão, siga `ADSENSE-CHECKLIST.md`. Não insira ID de editor de exemplo no `ads.txt` nem no HTML.
''')
    write("ADSENSE-CHECKLIST.md",'''# Checklist de preparação para o AdSense

## Já feito neste repositório

- [x] Site de usuário na raiz: `matheusbenson3-cmyk.github.io`
- [x] 18 artigos originais, com autor, datas, categorias e fontes
- [x] Páginas Sobre, Contato, Privacidade, Termos, Política editorial e Aviso financeiro
- [x] Navegação clara, busca, sitemap.xml, robots.txt, RSS e página 404
- [x] SEO técnico: canonical, meta description, Open Graph e dados estruturados
- [x] Calculadoras funcionais sem coleta de dados
- [x] Estrutura pronta para código de verificação e `ads.txt`

## Fazer na conta do Google AdSense

1. Criar ou acessar a conta com os dados corretos de pagamento e país.
2. Em **Sites → Novo site**, adicionar `matheusbenson3-cmyk.github.io`.
3. Copiar o método de verificação escolhido:
   - meta `google-adsense-account` ou script no `<head>` de todas as páginas; ou
   - linha do `ads.txt` fornecida pelo Google.
4. Substituir todo o conteúdo de `ads.txt` pela linha real da conta. Nunca usar `pub-XXXXXXXXXXXXXXXX`.
5. Confirmar no navegador que `https://matheusbenson3-cmyk.github.io/ads.txt` abre publicamente.
6. Em **Privacidade e mensagens**, configurar a mensagem de consentimento certificada para EEE/Reino Unido/Suíça antes de exibir anúncios personalizados nessas regiões.
7. Solicitar a revisão somente com o site completo no ar e sem páginas “em construção”.
8. Aguardar o status **Pronto/Ready**. `ads.txt` autorizado não significa, sozinho, que o site foi aprovado.
9. Depois da aprovação, ativar anúncios automáticos com moderação ou blocos manuais longe de botões e links, para evitar cliques acidentais.

## Manutenção que ajuda a aprovação e a permanência

- Publicar artigos novos com regularidade, sem copiar roteiros ou textos de terceiros.
- Revisar números, leis, taxas e prazos; atualizar a data do artigo quando corrigir algo relevante.
- Não clicar nos próprios anúncios nem pedir cliques.
- Não colocar anúncios em páginas vazias, de erro, login ou apenas de navegação.
- Manter privacidade, contato e política editorial acessíveis no rodapé.
''')
    print(f"Gerados {len(ARTICLES)} artigos e {len(urls)} URLs em {OUT}")

if __name__=="__main__": main()
