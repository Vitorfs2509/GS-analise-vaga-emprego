Ferramenta que analisa descrições de vagas e aponta termos potencialmente excludentes, gera score de inclusão e sugestões de reescrita.
Frontend em Streamlit. Persistência prevista em SQLite. Backend (a ser concluído) em FastAPI.

▶️ Como rodar (Frontend)
Windows (PowerShell)
cd "C:\caminho\para\gs-emprego"

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r .\frontend\requirements.txt

# criar .env a partir do exemplo
copy .\frontend\.env.example .\frontend\.env
# garanta que tem: API_URL=http://localhost:8000

# rodar o app
python -m streamlit run .\frontend\app.py

macOS / Linux
cd /caminho/para/gs-emprego

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r frontend/requirements.txt

cp frontend/.env.example frontend/.env
# edite API_URL=http://localhost:8000

python -m streamlit run frontend/app.py


Dica: Se o backend ainda não estiver pronto, ative o “Modo Offline (usar análise local)” na barra lateral do app. O front usará o CSV frontend/data/termos_vies.csv para analisar.

🗄️ Banco de dados (SQLite)

Schema já pronto em db/schema.sql.

Criar o arquivo do banco (db/biaschecker.db):

# com a venv ativa
python .\db\init_db.py
python .\db\peek_db.py  # opcional, só para checar

🧪 Teste rápido (modo offline)

Com o app aberto, ligue Modo Offline e cole o texto abaixo para ver o score e os problemas:

Buscamos um profissional com disponibilidade total, incansável e capaz de trabalhar sob pressão.
Preferência por perfil jovem/recém-formado. Inglês nativo. Faixa salarial a combinar.

🔌 Contrato da API (para o colega do backend)

Base URL: http://localhost:8000

Observações importantes para o backend

CORS: habilitar para permitir chamadas do Streamlit.

Swagger: /docs ligado (FastAPI padrão).

Validação: recusar payload vazio; limitar tamanho máximo do texto.

Escoragem: pode começar com regra simples (ex.: -7 por termo encontrado, mínimo 0).

Regras/IA: combinar lista de termos (CSV) + prompts/LLM se quiser melhorar as sugestões.

Caminho do DB: db/biaschecker.db (relativo ao repo). Criar se não existir usando db/schema.sql.

Exemplo de curl
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"text":"Disponibilidade total, inglês nativo, faixa salarial a combinar."}'

🧱 CSV de termos (modo offline e base para o backend)

frontend/data/termos_vies.csv (colunas: categoria, termo, dica_inclusiva, explicacao) — já inclui exemplos como:

Idade: “jovem”, “recém-formado”

Carga/Disponibilidade: “disponibilidade total”, “trabalhar sob pressão”, “incansável”, “horas extras/finais de semana”

Transparência: “faixa salarial a combinar”

Idioma: “nativo”

Jargões competitivos: “rockstar”, “ninja” (opcional)

🧾 Exportações (frontend)

CSV: problemas detectados (categoria, trecho, explicação, sugestão)

JSON: resposta da análise

PDF: relatório resumido (score + lista de problemas)

✅ Status atual

Front Streamlit: OK

Modo Offline: OK

Schema SQLite + scripts: OK

Backend FastAPI: pendente (a desenvolver)

Integração final e histórico: pendente (após backend)