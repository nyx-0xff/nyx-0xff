import html
import json
import os
import re
import urllib.request
from datetime import datetime, timezone, timedelta

USUARIO = os.environ.get("GITHUB_USER", "nyx-0xff")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
FUSO_BR = timezone(timedelta(hours=-3))

TEMAS = {
    "dark": {
        "bg": "#0D1117",
        "card_inner": "#161B22",
        "border": "#30363D",
        "divider": "#21262D",
        "track": "#21262D",
        "text": "#C9D1D9",
        "strong": "#FFFFFF",
        "muted": "#8B949E",
        "accent": "#FF003C",
    },
    "light": {
        "bg": "#FFFFFF",
        "card_inner": "#F6F8FA",
        "border": "#D0D7DE",
        "divider": "#EAEEF2",
        "track": "#EAEEF2",
        "text": "#57606A",
        "strong": "#1F2328",
        "muted": "#6E7781",
        "accent": "#FF003C",
    },
}


def requisitar_api(url: str, padrao):
    cabecalhos = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USUARIO}-atualizador",
    }
    if TOKEN:
        cabecalhos["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=cabecalhos)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return padrao


def formatar_data_br(iso_str: str) -> str:
    if not iso_str:
        return "-"
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.astimezone(FUSO_BR).strftime("%d/%m/%Y")
    except Exception:
        return "-"


def limitar_texto(texto: str, maximo: int) -> str:
    texto = " ".join((texto or "").split())
    if len(texto) <= maximo:
        return texto
    return texto[: maximo - 3] + "..."


def gerar_lista_repos(repos: list) -> str:
    projetos = [r for r in repos if r.get("name", "").lower() != USUARIO.lower()]

    if not projetos:
        return (
            "> _Nenhum projeto publicado ainda. Assim que você criar qualquer repositório público novo, ele aparece aqui sozinho._"
        )

    linhas = []
    for repo in projetos[:12]:
        nome = repo.get("name", "repositorio")
        link = repo.get("html_url", f"https://github.com/{USUARIO}")
        desc = limitar_texto(repo.get("description") or "Projeto em desenvolvimento.", 125)
        lang = repo.get("language") or "Geral"
        stars = repo.get("stargazers_count", 0)
        forks = repo.get("forks_count", 0)
        atualizado = formatar_data_br(repo.get("pushed_at") or repo.get("updated_at", ""))
        linhas.append(
            f"- [**{nome}**]({link}) · `{lang}` · ⭐ {stars} · 🍴 {forks} · _atualizado em {atualizado}_\n"
            f"  {desc}"
        )

    agora = datetime.now(FUSO_BR).strftime("%d/%m/%Y às %H:%M")
    linhas.append(f"\n<sub>Sincronizado automaticamente em {agora} (horário de Brasília).</sub>")
    return "\n".join(linhas)


def traduzir_evento(ev: dict) -> str:
    tipo = ev.get("type", "")
    repo = ev.get("repo", {}).get("name", "")
    data = formatar_data_br(ev.get("created_at", ""))
    payload = ev.get("payload", {})
    url_repo = f"https://github.com/{repo}" if repo else f"https://github.com/{USUARIO}"

    if tipo == "PushEvent":
        qtd = len(payload.get("commits", []))
        texto_qtd = f"{qtd} commit(s)" if qtd > 0 else "atualização de código"
        return f"- `{data}` · Enviou **{texto_qtd}** em [**{repo}**]({url_repo})"
    if tipo == "CreateEvent":
        ref_type = payload.get("ref_type", "recurso")
        if ref_type == "repository":
            return f"- `{data}` · Criou o repositório [**{repo}**]({url_repo})"
        return f"- `{data}` · Criou nova branch/tag em [**{repo}**]({url_repo})"
    if tipo == "WatchEvent":
        return f"- `{data}` · Deu estrela em [**{repo}**]({url_repo})"
    if tipo == "ForkEvent":
        return f"- `{data}` · Fez fork de [**{repo}**]({url_repo})"
    if tipo == "IssuesEvent":
        return f"- `{data}` · Movimentou issue em [**{repo}**]({url_repo})"
    if tipo == "PullRequestEvent":
        return f"- `{data}` · Atualizou Pull Request em [**{repo}**]({url_repo})"
    return ""


def gerar_lista_atividade(eventos: list) -> str:
    linhas = []
    for ev in eventos:
        item = traduzir_evento(ev)
        if item:
            linhas.append(item)
        if len(linhas) >= 5:
            break

    if not linhas:
        return "> _Sem atividades públicas recentes registradas ainda._"

    return "\n".join(linhas)


def gerar_svg_stats(
    total_repos: int,
    total_stars: int,
    total_forks: int,
    seguidores: int,
    data_atual: str,
    tema: dict,
) -> str:
    return f"""<svg width="380" height="198" viewBox="0 0 380 198" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="0.5" y="0.5" width="379" height="197" rx="10" fill="{tema['bg']}" stroke="{tema['border']}"/>
  <rect x="0" y="0" width="380" height="4" rx="2" fill="{tema['accent']}"/>
  <text x="20" y="34" fill="{tema['accent']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="14" font-weight="700">// ESTATÍSTICAS · {html.escape(USUARIO)}</text>
  <line x1="20" y1="47" x2="360" y2="47" stroke="{tema['divider']}" stroke-width="1"/>

  <text x="20" y="77" fill="{tema['text']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13">Repositórios públicos</text>
  <text x="360" y="77" text-anchor="end" fill="{tema['strong']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="14" font-weight="700">{total_repos}</text>

  <text x="20" y="105" fill="{tema['text']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13">Estrelas recebidas</text>
  <text x="360" y="105" text-anchor="end" fill="{tema['accent']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="14" font-weight="700">{total_stars}</text>

  <text x="20" y="133" fill="{tema['text']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13">Forks nos projetos</text>
  <text x="360" y="133" text-anchor="end" fill="{tema['strong']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="14" font-weight="700">{total_forks}</text>

  <text x="20" y="161" fill="{tema['text']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13">Seguidores</text>
  <text x="360" y="161" text-anchor="end" fill="{tema['strong']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="14" font-weight="700">{seguidores}</text>

  <text x="20" y="185" fill="{tema['muted']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10">Atualizado em {html.escape(data_atual)} · sync automático</text>
</svg>
"""


def gerar_svg_linguagens(contagem_langs: dict, tema: dict) -> str:
    total_bytes = sum(contagem_langs.values())
    top = sorted(contagem_langs.items(), key=lambda x: x[1], reverse=True)[:4]
    cores = ["#FF003C", "#FF4D79", "#A855F7", "#0EA5E9"]

    blocos = []
    if not top or total_bytes == 0:
        blocos.append(
            f'<text x="20" y="102" fill="{tema["muted"]}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13">Suba seu primeiro código Python</text>'
        )
        blocos.append(
            f'<text x="20" y="124" fill="{tema["muted"]}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12">para preencher o gráfico automaticamente.</text>'
        )
    else:
        y = 74
        for idx, (lang, qtd) in enumerate(top):
            pct = (qtd / total_bytes) * 100
            largura = max(8, int((pct / 100) * 340))
            cor = cores[idx % len(cores)]
            blocos.append(
                f'<text x="20" y="{y}" fill="{tema["text"]}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12">{html.escape(lang)}</text>'
            )
            blocos.append(
                f'<text x="360" y="{y}" text-anchor="end" fill="{tema["strong"]}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" font-weight="700">{pct:.1f}%</text>'
            )
            blocos.append(
                f'<rect x="20" y="{y + 6}" width="340" height="7" rx="3.5" fill="{tema["track"]}"/>'
            )
            blocos.append(
                f'<rect x="20" y="{y + 6}" width="{largura}" height="7" rx="3.5" fill="{cor}"/>'
            )
            y += 30

    conteudo = "\n  ".join(blocos)
    return f"""<svg width="380" height="198" viewBox="0 0 380 198" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="0.5" y="0.5" width="379" height="197" rx="10" fill="{tema['bg']}" stroke="{tema['border']}"/>
  <rect x="0" y="0" width="380" height="4" rx="2" fill="{tema['accent']}"/>
  <text x="20" y="34" fill="{tema['accent']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="14" font-weight="700">// LINGUAGENS MAIS USADAS</text>
  <line x1="20" y1="47" x2="360" y2="47" stroke="{tema['divider']}" stroke-width="1"/>
  {conteudo}
</svg>
"""


def gerar_svg_resumo(
    ultimo_repo: str,
    lang_principal: str,
    total_projetos: int,
    hora_atual: str,
    tema: dict,
) -> str:
    return f"""<svg width="768" height="128" viewBox="0 0 768 128" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="0.5" y="0.5" width="767" height="127" rx="10" fill="{tema['bg']}" stroke="{tema['border']}"/>
  <rect x="0" y="0" width="768" height="4" rx="2" fill="{tema['accent']}"/>
  <text x="22" y="32" fill="{tema['accent']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" font-weight="700">// PAINEL DE SINCRONIZAÇÃO · {html.escape(USUARIO)}</text>
  <text x="746" y="32" text-anchor="end" fill="{tema['muted']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11">sync: {html.escape(hora_atual)} BRT</text>
  <line x1="22" y1="44" x2="746" y2="44" stroke="{tema['divider']}" stroke-width="1"/>

  <rect x="22" y="56" width="228" height="54" rx="8" fill="{tema['card_inner']}" stroke="{tema['border']}"/>
  <text x="34" y="76" fill="{tema['muted']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11">ÚLTIMO REPOSITÓRIO</text>
  <text x="34" y="98" fill="{tema['strong']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" font-weight="700">{html.escape(limitar_texto(ultimo_repo, 24))}</text>

  <rect x="270" y="56" width="228" height="54" rx="8" fill="{tema['card_inner']}" stroke="{tema['border']}"/>
  <text x="282" y="76" fill="{tema['muted']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11">LINGUAGEM PRINCIPAL</text>
  <text x="282" y="98" fill="{tema['accent']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" font-weight="700">{html.escape(limitar_texto(lang_principal, 24))}</text>

  <rect x="518" y="56" width="228" height="54" rx="8" fill="{tema['card_inner']}" stroke="{tema['border']}"/>
  <text x="530" y="76" fill="{tema['muted']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11">PROJETOS NO PORTFÓLIO</text>
  <text x="530" y="98" fill="{tema['strong']}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" font-weight="700">{total_projetos} ativo(s)</text>
</svg>
"""


def substituir_bloco(texto: str, marcador: str, conteudo: str) -> str:
    inicio = f"<!-- {marcador}:START -->"
    fim = f"<!-- {marcador}:END -->"
    bloco = f"{inicio}\n{conteudo}\n{fim}"
    padrao = rf"{re.escape(inicio)}.*?{re.escape(fim)}"
    return re.sub(padrao, lambda _: bloco, texto, flags=re.DOTALL)


def main():
    usuario_info = requisitar_api(f"https://api.github.com/users/{USUARIO}", {})
    repos = requisitar_api(
        f"https://api.github.com/users/{USUARIO}/repos?sort=pushed&per_page=100", []
    )
    eventos = requisitar_api(
        f"https://api.github.com/users/{USUARIO}/events/public?per_page=30", []
    )

    if not isinstance(repos, list):
        repos = []
    if not isinstance(eventos, list):
        eventos = []

    projetos = [r for r in repos if r.get("name", "").lower() != USUARIO.lower()]
    total_repos = usuario_info.get("public_repos", len(repos))
    seguidores = usuario_info.get("followers", 0)
    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    total_forks = sum(r.get("forks_count", 0) for r in repos)

    contagem_langs = {}
    for repo in repos[:25]:
        if repo.get("fork"):
            continue
        langs_url = repo.get("languages_url")
        if not langs_url:
            continue
        langs = requisitar_api(langs_url, {})
        if isinstance(langs, dict):
            for lang, qtd in langs.items():
                contagem_langs[lang] = contagem_langs.get(lang, 0) + qtd

    lang_principal = (
        max(contagem_langs.items(), key=lambda x: x[1])[0]
        if contagem_langs
        else "Python"
    )
    ultimo_repo = projetos[0]["name"] if projetos else USUARIO

    agora_br = datetime.now(FUSO_BR)
    data_br = agora_br.strftime("%d/%m/%Y")
    hora_br = agora_br.strftime("%d/%m %H:%M")

    os.makedirs("assets", exist_ok=True)

    for modo, tema in TEMAS.items():
        with open(f"assets/stats-{modo}.svg", "w", encoding="utf-8") as f:
            f.write(
                gerar_svg_stats(
                    total_repos, total_stars, total_forks, seguidores, data_br, tema
                )
            )
        with open(f"assets/linguagens-{modo}.svg", "w", encoding="utf-8") as f:
            f.write(gerar_svg_linguagens(contagem_langs, tema))
        with open(f"assets/resumo-{modo}.svg", "w", encoding="utf-8") as f:
            f.write(
                gerar_svg_resumo(
                    ultimo_repo, lang_principal, len(projetos), hora_br, tema
                )
            )

    with open("README.md", "r", encoding="utf-8") as f:
        readme = f.read()

    readme = substituir_bloco(readme, "REPOS", gerar_lista_repos(repos))
    readme = substituir_bloco(readme, "ATIVIDADE", gerar_lista_atividade(eventos))

    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)


if __name__ == "__main__":
    main()
