import re
import csv
import time
from datetime import datetime
import requests
from bs4 import BeautifulSoup

# Bibliotecas nativas para e-mail
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ==========================================
# 1. CONFIGURAÇÕES
# ==========================================
PRODUTOS = [
    {
        "nome": "RTX 4060 Ti 16GB",
        "url": "https://www.kabum.com.br/produto/900231/...", # Lembre de por uma URL válida aqui
        "seletor": "span[class*='price']",
        "limite_alerta": 3200.00
    }
]
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

# Configurações do E-mail
EMAIL_REMETENTE = "fdavi07@gmail.com"
EMAIL_SENHA_APP = "augu vyli ecxd qbrq"  # Senha de App gerada no Google
EMAIL_DESTINATARIO = "fdavi07@gmail.com"

# ==========================================
# 2. COLETA E TRATAMENTO
# ==========================================
def limpar_preco(texto_bruto):
    """Transforma R$ 1.299,90 em 1299.90"""
    if not texto_bruto: 
        return None
    texto = re.sub(r"[Rr$\s]", "", texto_bruto)
    if "," in texto and "." in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif "," in texto:
        texto = texto.replace(",", ".")
    return float(texto)

def executar_coleta():
    """Faz a requisição HTTP e extrai as informações"""
    resultados = []
    for prod in PRODUTOS:
        try:
            response = requests.get(prod["url"], headers=HEADERS, timeout=15)
            soup = BeautifulSoup(response.text, "html.parser")
            
            elemento_preco = soup.select_one(prod["seletor"])
            if elemento_preco:
                preco_final = limpar_preco(elemento_preco.get_text())
                
                resultados.append({
                    "produto": prod["nome"],
                    "preco": preco_final,
                    "limite": prod["limite_alerta"],
                    "data": datetime.now().strftime("%d/%m/%Y %H:%M")
                })
        except Exception as e:
            print(f"❌ Erro ao coletar {prod['nome']}: {e}")
    return resultados

# ==========================================
# 3. ARMAZENAMENTO
# ==========================================
def salvar_no_historico(dados):
    """Salva os dados em uma planilha CSV"""
    arquivo_existe = False
    try:
        with open("historico_precos.csv", "r") as f: arquivo_existe = True
    except FileNotFoundError: 
        pass

    with open("historico_precos.csv", "a", newline="", encoding="utf-8") as f:
        campos = ["produto", "preco", "limite", "data"]
        escritor = csv.DictWriter(f, fieldnames=campos)
        if not arquivo_existe:
            escritor.writeheader()
        escritor.writerows(dados)

# ==========================================
# 4. ALERTAS POR E-MAIL
# ==========================================
def enviar_alerta_email(produto, preco_atual, limite):
    """Envia um e-mail simples"""
    print(f"📧 Enviando alerta por e-mail para {EMAIL_DESTINATARIO}...")
    
    msg = MIMEMultipart()
    msg['From'] = EMAIL_REMETENTE
    msg['To'] = EMAIL_DESTINATARIO
    msg['Subject'] = f"🚨 PROMOÇÃO: {produto} baixou de preço!"

    corpo = f"""
Olá!
O robô do seu Monitor de Preços detectou uma oportunidade!

📦 Produto: {produto}
🔥 Preço Atual: R$ {preco_atual:.2f}
🎯 Seu Limite Configurado: R$ {limite:.2f}

Boas compras!
    """
    msg.attach(MIMEText(corpo, 'plain'))

    try:
        servidor = smtplib.SMTP('smtp.gmail.com', 587)
        servidor.starttls()
        servidor.login(EMAIL_REMETENTE, EMAIL_SENHA_APP)
        servidor.sendmail(EMAIL_REMETENTE, EMAIL_DESTINATARIO, msg.as_string())
        servidor.quit()
        print("✅ E-mail de alerta enviado com sucesso!")
    except Exception as e:
        print(f"❌ Falha ao enviar e-mail: {e}")

def verificar_alertas(dados):
    """Analisa se o preço atual atingiu o objetivo"""
    for item in dados:
        if item["preco"] and item["preco"] <= item["limite"]:
            print(f"\n🚨 [ALERTA DE PROMOÇÃO DETECTADO] 🚨")
            print(f"O produto *{item['produto']}* baixou para R$ {item['preco']:.2f}!")
            # Dispara o e-mail
            enviar_alerta_email(item["produto"], item["preco"], item["limite"])

# ==========================================
# 5. AUTOMAÇÃO / ENGINE
# ==========================================
if __name__ == "__main__":
    print("🚀 Sistema de Monitoramento de Preços Inicializado!")
    print("Aperte CTRL+C a qualquer momento para parar.\n")
    
    while True:
        print(f"🔄 Iniciando ciclo de coleta em: {datetime.now().strftime('%H:%M:%S')}")
        
        dados = executar_coleta()       # 1. Coleta
        salvar_no_historico(dados)      # 2. Salva no CSV
        verificar_alertas(dados)        # 3. Analisa e manda e-mail se precisar
        
        print("✅ Ciclo finalizado. Próxima checagem em 1 minuto...\n")
        time.sleep(60)