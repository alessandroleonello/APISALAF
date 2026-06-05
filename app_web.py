import requests
import random
import string
import urllib.parse
import json
import hashlib
import base64
import time
import csv
import uuid
import io
import os
from flask import Flask, render_template_string, Response, request

app = Flask(__name__)
JOBS = {}

# ==========================================
# INTERFACE HTML / CSS / JS
# ==========================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Taskitos Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap" rel="stylesheet">
    <style>
        :root { --bg: #1C1412; --card: #2A1F1D; --text: #F3EBE9; --primary: #FF7B54; --success: #4CAF50; --border: #3d2f2b; }
        body { font-family: 'Inter', sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 20px; }
        .container { max-width: 1000px; margin: 0 auto; }
        h1 { text-align: center; color: var(--primary); font-weight: 800; }
        
        .setup-card { background: var(--card); padding: 20px; border-radius: 12px; margin-bottom: 30px; border: 1px solid var(--border); }
        label { font-weight: 600; font-size: 0.9em; color: #ccc; }
        textarea, input { width: 100%; padding: 12px; margin-top: 8px; margin-bottom: 15px; border-radius: 8px; border: 1px solid var(--border); background: #110d0c; color: #fff; box-sizing: border-box; font-family: monospace; resize: vertical; }
        textarea:focus, input:focus { outline: 2px solid var(--primary); }
        
        .divider { text-align: center; margin: 15px 0; color: #555; font-weight: bold; text-transform: uppercase; font-size: 0.85em; letter-spacing: 1px; }
        input[type="file"] { cursor: pointer; padding: 9px; }
        input[type="file"]::file-selector-button { background: var(--card); border: 1px solid var(--border); color: var(--text); padding: 6px 12px; border-radius: 4px; cursor: pointer; margin-right: 10px; transition: 0.2s; }
        
        button { background: var(--primary); color: #fff; border: none; padding: 14px 20px; border-radius: 8px; cursor: pointer; font-weight: bold; width: 100%; font-size: 1.1em; transition: 0.2s; }
        button:hover { opacity: 0.8; transform: translateY(-2px); }
        button:disabled { background: #555; cursor: not-allowed; transform: none; }
        
        .students-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 15px; margin-bottom: 30px; }
        .student-card { background: var(--card); padding: 20px; border-radius: 12px; border-left: 5px solid #555; border-right: 1px solid var(--border); border-top: 1px solid var(--border); border-bottom: 1px solid var(--border); transition: 0.3s; }
        .student-card.active { border-left-color: var(--primary); box-shadow: 0 4px 15px rgba(255, 123, 84, 0.1); }
        .student-card.done { border-left-color: var(--success); opacity: 0.8; }
        
        .student-name { font-weight: bold; font-size: 1.1em; margin-bottom: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .student-ra { font-size: 0.85em; color: #aaa; margin-bottom: 15px; font-family: monospace; }
        .student-status { display: flex; justify-content: space-between; font-size: 0.9em; font-weight: 600; }
        
        .progress-bar { background: #110d0c; height: 12px; border-radius: 6px; overflow: hidden; margin-top: 8px; }
        .progress-fill { background: var(--primary); height: 100%; width: 0%; transition: width 0.4s ease, background 0.4s ease; }
        
        .log-box { background: #0a0706; color: #a5d6a7; font-family: 'Consolas', monospace; padding: 20px; border-radius: 12px; height: 250px; overflow-y: auto; font-size: 0.9em; border: 1px solid var(--border); line-height: 1.5; }
        .log-box b { color: #fff; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🤖 Painel de Automação Taskitos</h1>
        
        <div class="setup-card">
            <label>Opção 1: Enviar Planilha CSV (Colunas automáticas: Nome, RA, Dig. RA)</label>
            <input type="file" id="csvFile" accept=".csv">
            
            <div class="divider">ou</div>
            
            <label>Opção 2: Lista de RAs (um por linha):</label>
            <textarea id="ras" rows="3">0001167760293sp</textarea>
            
            <label>Senha Padrão da Secretaria Escolar:</label>
            <input type="password" id="senha" value="Lurdit@26">
            
            <button id="btnStart" onclick="start()">▶ Iniciar Processamento em Lote</button>
        </div>
        
        <div class="students-grid" id="studentsGrid"></div>
        
        <div class="log-box" id="logBox">
            Aguardando inicialização do sistema...<br>
        </div>
    </div>

    <script>
        async function start() {
            const fileInput = document.getElementById('csvFile');
            const rasText = document.getElementById('ras').value;
            const senha = document.getElementById('senha').value;
            
            if (!senha) return alert('Preencha a senha!');
            
            const formData = new FormData();
            formData.append('senha', senha);
            if (fileInput.files.length > 0) {
                formData.append('file', fileInput.files[0]);
            } else {
                formData.append('ras', rasText);
            }
            
            document.getElementById('btnStart').disabled = true;
            document.getElementById('btnStart').innerText = "Processando...";
            
            try {
                const res = await fetch('/create_job', { method: 'POST', body: formData });
                const jobData = await res.json();
                
                if (jobData.error) {
                    alert(jobData.error);
                    throw new Error(jobData.error);
                }
                
                const grid = document.getElementById('studentsGrid');
                grid.innerHTML = '';
                document.getElementById('logBox').innerHTML = 'Conectando ao servidor backend...<br>';
                
                jobData.students.forEach(st => {
                    grid.innerHTML += `
                        <div class="student-card" id="card-${st.ra}">
                            <div class="student-name" id="name-${st.ra}">${st.name}</div>
                            <div class="student-ra">${st.ra}</div>
                            <div class="student-status">
                                <span id="label-${st.ra}">Na fila</span>
                                <span id="count-${st.ra}">0/0</span>
                            </div>
                            <div class="progress-bar"><div class="progress-fill" id="prog-${st.ra}"></div></div>
                        </div>
                    `;
                });

                const evtSource = new EventSource('/stream?job_id=' + jobData.job_id);
            
            evtSource.onmessage = function(e) {
                const data = JSON.parse(e.data);
                
                if (data.type === 'log') {
                    const logBox = document.getElementById('logBox');
                    logBox.innerHTML += data.msg + '<br>';
                    logBox.scrollTop = logBox.scrollHeight;
                } 
                else if (data.type === 'student_info') {
                    document.getElementById(`name-${data.ra}`).innerText = data.name;
                    document.getElementById(`card-${data.ra}`).classList.add('active');
                    document.getElementById(`label-${data.ra}`).innerText = "Analisando...";
                }
                else if (data.type === 'tasks_found') {
                    document.getElementById(`count-${data.ra}`).innerText = `0/${data.total}`;
                    if (data.total === 0) {
                        document.getElementById(`card-${data.ra}`).classList.remove('active');
                        document.getElementById(`card-${data.ra}`).classList.add('done');
                        document.getElementById(`label-${data.ra}`).innerText = "Sem pendências!";
                        document.getElementById(`prog-${data.ra}`).style.width = '100%';
                        document.getElementById(`prog-${data.ra}`).style.background = 'var(--success)';
                    } else {
                        document.getElementById(`label-${data.ra}`).innerText = "Resolvendo...";
                    }
                }
                else if (data.type === 'task_done') {
                    document.getElementById(`count-${data.ra}`).innerText = `${data.done}/${data.total}`;
                    const pct = (data.done / data.total) * 100;
                    document.getElementById(`prog-${data.ra}`).style.width = pct + '%';
                    
                    if (data.done === data.total) {
                        document.getElementById(`card-${data.ra}`).classList.remove('active');
                        document.getElementById(`card-${data.ra}`).classList.add('done');
                        document.getElementById(`label-${data.ra}`).innerText = "Finalizado!";
                        document.getElementById(`prog-${data.ra}`).style.background = 'var(--success)';
                    }
                }
                else if (data.type === 'done') {
                    document.getElementById('btnStart').disabled = false;
                    document.getElementById('btnStart').innerText = "▶ Iniciar Processamento em Lote";
                    document.getElementById('logBox').innerHTML += '<br><b style="color:var(--success)">=== TODOS OS ALUNOS PROCESSADOS COM SUCESSO ===</b><br>';
                    evtSource.close();
                }
            };
            
            evtSource.onerror = function(err) {
                evtSource.close();
                document.getElementById('btnStart').disabled = false;
                document.getElementById('btnStart').innerText = "▶ Tentar Continuar / Reiniciar";
                const logBox = document.getElementById('logBox');
                logBox.innerHTML += '<br><b style="color:#f44336">Conexão interrompida (Erro de Rede/Timeout).</b><br>';
                logBox.scrollTop = logBox.scrollHeight;
            };
            
            } catch (err) {
                document.getElementById('btnStart').disabled = false;
                document.getElementById('btnStart').innerText = "▶ Iniciar Processamento em Lote";
            }
        }
    </script>
</body>
</html>
"""

# ==========================================
# LÓGICA DO BACKEND EM PYTHON
# ==========================================
def gerar_hex_aleatorio(tamanho):
    return ''.join(random.choices(string.hexdigits[:16].lower(), k=tamanho))

def obter_cabecalhos_iptv(api_key=None):
    req_id = f"|{gerar_hex_aleatorio(32)}.{gerar_hex_aleatorio(16)}"
    headers = {"Accept": "*/*", "Content-Type": "application/json", "X-Api-Realm": "edusp", "X-Api-Platform": "webclient", "Request-Id": req_id, "Traceparent": f"00-{gerar_hex_aleatorio(32)}-{gerar_hex_aleatorio(16)}-01", "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
    if api_key: headers["X-Api-Key"] = api_key
    return headers

def obter_token_captcha():
    try:
        res = requests.get("https://taskitos.cupiditys.lol/captcha/challenge").json()
        salt, challenge = res.get("salt"), res.get("challenge")
        number = 0
        while hashlib.sha256(f"{salt}{number}".encode('utf-8')).hexdigest() != challenge: number += 1
        payload_b64 = base64.b64encode(json.dumps({"algorithm": res.get("algorithm", "SHA-256"), "challenge": challenge, "number": number, "salt": salt, "signature": res.get("signature")}).encode('utf-8')).decode('utf-8')
        return requests.post("https://taskitos.cupiditys.lol/captcha/verify", json={"payload": payload_b64}).json().get("token")
    except: return None

def automatizar_tarefas_stream(ra, senha, nome_aluno_pre="Aguardando..."):
    yield {"type": "log", "msg": f"<b>[{ra}]</b> Efetuando login na Secretaria da Educação..."}
    
    if nome_aluno_pre and nome_aluno_pre != "Aguardando...":
        yield {"type": "student_info", "ra": ra, "name": nome_aluno_pre}
        
    # 1. Login SED (Puxando o nome do Aluno)
    sed_headers = {"Content-Type": "application/json", "ocp-apim-subscription-key": "d701a2043aa24d7ebb37e9adf60d043b", "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
    resposta_sed = requests.post("https://sedintegracoes.educacao.sp.gov.br/saladofuturobffapi/credenciais/api/LoginCompletoToken", headers=sed_headers, json={"user": ra, "senha": senha})
    if not resposta_sed.ok:
        if "<html" in resposta_sed.text.lower() or "<svg" in resposta_sed.text.lower():
            yield {"type": "log", "msg": f"<span style='color:#f44336'>[{ra}] Erro: SED bloqueou o acesso (Firewall/Captcha).</span>"}
        else:
            yield {"type": "log", "msg": f"<span style='color:#f44336'>[{ra}] Erro: RA ou Senha inválidos.</span>"}
        return
        
    dados_sed = resposta_sed.json()
    nome_aluno = dados_sed.get("user", {}).get("name", nome_aluno_pre).title()
    if nome_aluno_pre == "Aguardando...":
        yield {"type": "student_info", "ra": ra, "name": nome_aluno}
    yield {"type": "log", "msg": f"[{ra}] Conectado como: <b>{nome_aluno}</b>"}
    
    # 2. Login IP.TV
    resposta_iptv = requests.post("https://edusp-api.ip.tv/registration/edusp/token", headers=obter_cabecalhos_iptv(), json={"token": dados_sed.get("token")})
    if not resposta_iptv.ok:
        yield {"type": "log", "msg": f"<span style='color:#f44336'>[{ra}] Erro na plataforma IP.TV: {resposta_iptv.status_code}</span>"}
        return
    auth_token = resposta_iptv.json().get("auth_token")
    
    # 3. Buscar Atividades
    resposta_salas = requests.get("https://edusp-api.ip.tv/room/user", headers=obter_cabecalhos_iptv(auth_token))
    if not resposta_salas.ok:
        yield {"type": "log", "msg": f"<span style='color:#f44336'>[{ra}] Erro ao buscar salas.</span>"}
        return
    salas = resposta_salas.json().get("rooms", [])
    tarefas_para_fazer = []
    
    for sala in salas:
        for expired_only, filter_expired in [("false", "true"), ("true", "false")]:
            qs = urllib.parse.urlencode({"expired_only": expired_only, "limit": 100, "offset": 0, "filter_expired": filter_expired, "is_exam": "false", "with_answer": "true", "is_essay": "false", "publication_target": sala.get("name"), "answer_statuses": ["draft", "pending"], "with_apply_moment": "true"}, doseq=True)
            res_tarefas = requests.get(f"https://edusp-api.ip.tv/tms/task/todo?{qs}", headers=obter_cabecalhos_iptv(auth_token))
            if res_tarefas.ok:
                for ativ in res_tarefas.json(): tarefas_para_fazer.append((ativ.get('id'), sala.get("name"), ativ.get('title'), ativ.get('answer_id', 0)))
                    
    total = len(tarefas_para_fazer)
    yield {"type": "tasks_found", "ra": ra, "total": total}
    yield {"type": "log", "msg": f"[{ra}] Foram encontradas {total} atividades pendentes."}
    if total == 0: return

    # 4. Resolver Atividades
    for idx, (ativ_id, sala_code, titulo, answer_id) in enumerate(tarefas_para_fazer, 1):
        yield {"type": "log", "msg": f"[{ra}] ({idx}/{total}) Enviando: {titulo}..."}
        
        res_licao = requests.get(f"https://edusp-api.ip.tv/tms/task/{ativ_id}/apply/?preview_mode=false&room_code={sala_code}", headers=obter_cabecalhos_iptv(auth_token))
        if not res_licao.ok:
            yield {"type": "log", "msg": f"<span style='color:#f44336'>[{ra}] ❌ Erro ao ler detalhes. Pulando...</span>"}
            continue
        licao = res_licao.json()
        
        token_captcha = obter_token_captcha()
        res = requests.post("https://taskitos.cupiditys.lol/api/complete", json={"x_auth_key": auth_token, "room_code": sala_code, "lesson_id": ativ_id, "draft": False, "lesson_info": licao, "time_spent": random.randint(1, 3) * 60, "answer_id": answer_id, "target_score": 100, "captchaToken": token_captcha})
        
        try:
            if res.json().get("status") == "success":
                yield {"type": "task_done", "ra": ra, "done": idx, "total": total}
                yield {"type": "log", "msg": f"<span style='color:var(--success)'>[{ra}] ✅ Concluído.</span>"}
            else:
                yield {"type": "log", "msg": f"<span style='color:#f44336'>[{ra}] ❌ Erro ao enviar: {res.text}</span>"}
        except:
            yield {"type": "log", "msg": f"<span style='color:#f44336'>[{ra}] ❌ Resposta inválida: Status {res.status_code}</span>"}
        time.sleep(2)

# ==========================================
# ROTAS DO SERVIDOR WEB
# ==========================================
@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/create_job', methods=['POST'])
def create_job():
    senha = request.form.get('senha')
    students = []
    
    if 'file' in request.files and request.files['file'].filename:
        file = request.files['file']
        content = file.stream.read().decode("utf-8-sig", errors="replace") # UTF-8-SIG remove marcas de formato do Excel nativamente
        delim = ';' if ';' in content.split('\n')[0] else ','
        stream = io.StringIO(content)
        reader = csv.DictReader(stream, delimiter=delim)
        
        headers = reader.fieldnames or []
        # Busca parcial flexível nas colunas para o caso do Excel exportar nomes levemente diferentes
        name_col = next((h for h in headers if h and 'nome' in h.lower()), None)
        ra_col = next((h for h in headers if h and 'ra' in h.lower() and 'dig' not in h.lower()), None)
        dig_col = next((h for h in headers if h and 'dig' in h.lower()), None)
        
        for row in reader:
            if ra_col and row.get(ra_col):
                ra_base = str(row[ra_col]).strip()
                dig = str(row[dig_col]).strip() if dig_col and row.get(dig_col) else ""
                name = str(row[name_col]).strip().title() if name_col and row.get(name_col) else "Aluno Desconhecido"
                
                # Remove pontos, traços ou formatações indesejadas que vierem do Excel
                ra_base = ''.join(filter(str.isalnum, ra_base))
                dig = ''.join(filter(str.isalnum, dig))
                if ra_base:
                    full_ra = f"{ra_base}{dig}sp".lower()
                    students.append({"ra": full_ra, "name": name})
    else:
        ras = request.form.get('ras', '').split('\n')
        for r in ras:
            if r.strip():
                students.append({"ra": r.strip(), "name": "Aguardando..."})
                
    if not students:
        return {"error": "Nenhum aluno válido encontrado. Verifique se o arquivo CSV possui as colunas corretas."}
        
    job_id = str(uuid.uuid4())
    JOBS[job_id] = {"senha": senha, "students": students}
    return {"job_id": job_id, "students": students}

@app.route('/stream')
def stream():
    job = JOBS.get(request.args.get('job_id'))
    if not job: return Response("Sessão inválida ou expirada.", status=404)
    
    def generate():
        yield f"data: {json.dumps({'type': 'log', 'msg': '<b>Iniciando processamento da fila...</b>'})}\n\n"
        while job['students']:
                st = job['students'][0]
                try:
                    for item in automatizar_tarefas_stream(st['ra'], job['senha'], st['name']):
                        yield f"data: {json.dumps(item)}\n\n"
                except Exception as e:
                    error_msg = f'<span style="color:#f44336">[{st["ra"]}] Erro inesperado (Possível bloqueio da SED): {str(e)}</span>'
                    yield f"data: {json.dumps({'type': 'log', 'msg': error_msg})}\n\n"
                job['students'].pop(0)
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
        if request.args.get('job_id') in JOBS: del JOBS[request.args.get('job_id')]
        
    return Response(generate(), mimetype='text/event-stream')

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    print(f"Servidor web rodando na porta {port}...")
    app.run(host='0.0.0.0', port=port, debug=False)