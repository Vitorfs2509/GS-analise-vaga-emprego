import os
import re
import json
import time
import requests
import pandas as pd
import streamlit as st
from fpdf import FPDF
from dotenv import load_dotenv

# ----- Config -----
st.set_page_config(page_title="Bias Checker Inclusivo", page_icon="✅", layout="centered")
load_dotenv()
DEFAULT_API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "data", "termos_vies.csv")

# ----- Helpers HTTP -----
def analyze_via_api(api_url: str, job_text: str, timeout=60):
    url = f"{api_url}/analyze"
    payload = {"text": job_text}
    r = requests.post(url, json=payload, timeout=timeout)
    r.raise_for_status()
    return r.json()

def fetch_history(api_url: str, limit=10, timeout=30):
    try:
        url = f"{api_url}/history?limit={limit}"
        r = requests.get(url, timeout=timeout)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return []

# ----- Helpers local (mock) -----
@st.cache_data(show_spinner=False)
def load_terms(csv_path: str) -> pd.DataFrame:
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        # normaliza colunas esperadas
        expected = ["categoria","termo","dica_inclusiva","explicacao"]
        rename_map = {
            "categoria":"categoria", "category":"categoria",
            "termo":"termo","term":"termo",
            "dica_inclusiva":"dica_inclusiva","suggestion":"dica_inclusiva",
            "explicacao":"explicacao","explanation":"explicacao"
        }
        df = df.rename(columns=rename_map)
        for c in expected:
            if c not in df.columns:
                df[c] = ""
        return df[expected].fillna("")
    # fallback mínimo
    return pd.DataFrame([
        {"categoria":"Gênero","termo":"ninja","dica_inclusiva":"Use 'especialista'","explicacao":"Jargão estereotipado."}
    ])

def _first_excerpt(text: str, match_span, window=90):
    start, end = match_span
    a = max(0, start - window)
    b = min(len(text), end + window)
    snip = text[a:b].replace("\n", " ")
    return snip.strip()

def analyze_local(job_text: str) -> dict:
    df = load_terms(CSV_PATH)
    text_lower = job_text.lower()
    issues = []
    seen_terms = set()

    for _, row in df.iterrows():
        term = str(row["termo"]).strip()
        if not term:
            continue
        pattern = re.compile(re.escape(term.lower()))
        m = pattern.search(text_lower)
        if m:
            seen_terms.add(term.lower())
            excerpt = _first_excerpt(job_text, m.span())
            issues.append({
                "category": row["categoria"],
                "excerpt": excerpt,
                "explanation": row["explicacao"],
                "suggestion": row["dica_inclusiva"],
                "term": term
            })

    # score simples: -7 por termo único encontrado
    score = max(0, 100 - 7*len(seen_terms))
    suggestions = []
    for it in issues:
        if it["suggestion"] and it["suggestion"] not in suggestions:
            suggestions.append(it["suggestion"])

    summary = (
        f"Foram encontrados {len(issues)} ponto(s) potencialmente excludente(s). "
        f"Score de inclusão estimado: {score}/100. "
        "Considere aplicar as reescritas sugeridas e tornar requisitos mais objetivos."
    )

    # em modo local não há id persistido
    return {
        "score": score,
        "summary": summary,
        "issues": issues,
        "suggestions": suggestions,
        "analysis_id": None
    }

def make_pdf(report: dict) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "Bias Checker Inclusivo - Relatorio", ln=True)

    score = report.get("score", 0)
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 8, f"Score de Inclusao: {score}/100", ln=True)

    summary = report.get("summary", "")
    if summary:
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 8, "Resumo:", ln=True)
        pdf.set_font("Arial", size=11)
        for line in summary.split("\n"):
            pdf.multi_cell(0, 6, line)

    issues = report.get("issues", [])
    if issues:
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 8, "Problemas Detectados:", ln=True)
        pdf.set_font("Arial", size=11)
        for idx, it in enumerate(issues, start=1):
            pdf.multi_cell(0, 6, f"{idx}) Categoria: {it.get('category','')}")
            if it.get("excerpt"):
                pdf.multi_cell(0, 6, f"Trecho: {it['excerpt']}")
            if it.get("explanation"):
                pdf.multi_cell(0, 6, f"Explicacao: {it['explanation']}")
            if it.get("suggestion"):
                pdf.multi_cell(0, 6, f"Sugestao: {it['suggestion']}")
            pdf.ln(2)

    return pdf.output(dest="S").encode("latin-1", errors="ignore")

def to_csv_bytes(issues: list) -> bytes:
    if not issues:
        df = pd.DataFrame(columns=["categoria","trecho","explicacao","sugestao"])
    else:
        rows = []
        for it in issues:
            rows.append({
                "categoria": it.get("category",""),
                "trecho": it.get("excerpt",""),
                "explicacao": it.get("explanation",""),
                "sugestao": it.get("suggestion",""),
            })
        df = pd.DataFrame(rows)
    return df.to_csv(index=False).encode("utf-8")

# ----- UI -----
st.title("✅ Bias Checker Inclusivo")
st.caption("Cole a descrição da vaga, clique em Analisar e veja score, problemas e reescritas inclusivas.")

st.sidebar.header("Configurações")
api_url = st.sidebar.text_input("API URL", value=DEFAULT_API_URL)
use_mock = st.sidebar.toggle("Modo Offline (usar análise local)", value=False)
st.sidebar.write("Histórico (requer backend)")
if st.sidebar.button("Carregar histórico"):
    if not use_mock:
        hist = fetch_history(api_url, limit=10)
        st.session_state["history"] = hist
        st.sidebar.success(f"{len(hist)} análises carregadas." if hist else "Sem histórico disponível.")
    else:
        st.sidebar.info("Histórico offline não disponível (sem backend).")

job_text = st.text_area("Descrição da vaga", height=240, placeholder="Cole aqui o texto completo da vaga...")

c1, c2 = st.columns([1,1])
with c1:
    do_analyze = st.button("🔎 Analisar", use_container_width=True)
with c2:
    if st.button("🧹 Limpar", use_container_width=True):
        st.rerun()

if do_analyze:
    if not job_text.strip():
        st.warning("Cole a descrição da vaga antes de analisar.")
    else:
        with st.spinner("Analisando..."):
            try:
                start = time.time()
                if not use_mock:
                    result = analyze_via_api(api_url, job_text)
                else:
                    result = analyze_local(job_text)
                elapsed = time.time() - start
                st.success(f"Concluído em {elapsed:.2f}s")

                score = result.get("score", 0)
                st.subheader("Resultado")
                st.progress(min(max(score,0),100))
                st.metric("Score de Inclusão", f"{score}/100")

                if result.get("summary"):
                    st.markdown("**Resumo**")
                    st.write(result["summary"])

                issues = result.get("issues", [])
                if issues:
                    st.markdown("**Problemas detectados**")
                    for i, it in enumerate(issues, start=1):
                        with st.expander(f"#{i} • {it.get('category','Sem categoria')}"):
                            if it.get("excerpt"):
                                st.markdown(f"**Trecho:** {it['excerpt']}")
                            if it.get("explanation"):
                                st.markdown(f"**Por quê é um problema:** {it['explanation']}")
                            if it.get("suggestion"):
                                st.markdown(f"**Sugestão inclusiva:** {it['suggestion']}")

                suggestions = result.get("suggestions", [])
                if suggestions:
                    st.markdown("**Reescritas / Sugestões gerais**")
                    for s in suggestions:
                        st.write(f"- {s}")

                st.markdown("---")
                d1, d2, d3 = st.columns(3)
                with d1:
                    st.download_button("⬇️ CSV", data=to_csv_bytes(issues), file_name="relatorio_bias.csv", mime="text/csv")
                with d2:
                    st.download_button("⬇️ JSON", data=json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8"),
                                       file_name="relatorio_bias.json", mime="application/json")
                with d3:
                    st.download_button("⬇️ PDF", data=make_pdf(result),
                                       file_name="relatorio_bias.pdf", mime="application/pdf")

                if result.get("analysis_id") is not None and not use_mock:
                    st.info(f"ID da análise: {result['analysis_id']} — veja /analysis/{result['analysis_id']} no backend.")

            except requests.exceptions.ConnectionError:
                st.error("Não consegui falar com a API. Ative o 'Modo Offline' na barra lateral ou ajuste a URL.")
            except requests.HTTPError as e:
                st.error(f"Erro HTTP: {e.response.status_code} - {e.response.text}")
            except Exception as e:
                st.error(f"Erro inesperado: {e}")

st.caption("Frontend em Streamlit • Ajuste a URL da API na barra lateral • Ative o Modo Offline para usar análise local.")
