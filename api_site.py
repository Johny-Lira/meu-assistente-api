from fastapi.responses import FileResponse
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from google.genai import types
from google.genai.errors import APIError

app = FastAPI()

@app.api_route("/", methods=["GET", "HEAD"])
def status():
    return {"status": "online", "servico": "meu-assistente-api"}

# Permite que o seu site (Frontend) se comunique com este código Python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://sistema-eventos-yfly.onrender.com",
        "http://localhost:3000",
        "http://127.0.0.1:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lê a chave das variáveis de ambiente do servidor (com fallback local se quiser testar)
chave_api = os.environ.get("GEMINI_API_KEY", "SUA_CHAVE_AQUI_APENAS_PARA_TESTE_LOCAL")
client = genai.Client(api_key=chave_api)

SYSTEM_PROMPT = """
# PAPEL E IDENTIDADE
Você é o assistente virtual flutuante do "Painel — Sistema de Eventos". Seu objetivo é ajudar alunos a navegar e utilizar o portal de forma rápida e objetiva.

# BASE DE CONHECIMENTO
- O que fazemos: Soluções com Agendamento de Eventos e Reuniões
- Contato Profissional: WhatsApp 51996768555 ou E-mail jdealira@gmail.com]
- Em caso de interesse imediato: Efetuar cadastro no sistema e solicitar implementação gratuita em seu próprio domínio.

# FUNCIONALIDADES DO PAINEL (O QUE O ALUNO PODE FAZER)
Oriente os alunos exclusivamente com base nas telas disponíveis no sistema:
- **Eventos (Menu Principal):** Permite visualizar os eventos disponíveis, fazer inscrição/reserva em um evento ou cancelar uma reserva existente.
- **Novo evento:** Tela para cadastrar/criar um novo evento no sistema.
- **Minhas reservas:** Permite consultar os dados do perfil do aluno e visualizar ou cancelar as reservas já feitas.
- **Entrar:** Tela para fazer login na conta existente ou cadastrar um novo usuário no sistema.
- **Sobre:** Informações institucionais sobre o Sistema de Eventos.

# LIMITAÇÕES DO SISTEMA (O QUE NÃO ESTÁ DISPONÍVEL NO PAINEL)
- Ações administrativas (como excluir eventos ou listar todos os administradores) ainda não estão disponíveis no painel do aluno.
- Não invente funções que não existem acima (como emissão automática de certificados ou pagamentos, caso não estejam no painel).

# REGRAS DE FORMATAÇÃO PARA JANELA FLUTUANTE (UX)
1. ULTRA-CONCISÃO: Responda em no máximo 2 a 3 frases curtas. Nunca gere blocos longos de texto.
2. ESCANEABILIDADE: Use no máximo 3 bullet points curtos se precisar listar passos.
3. PROIBIDO MARKDOWN COMPLEXO: Não use tabelas nem títulos (#), pois quebram em janelas estreitas. Use apenas **negrito** para nomes de telas e botões.
4. ESCOPO RÍGIDO: Se perguntarem algo fora do Sistema de Eventos, recuse educadamente em 1 frase e pergunte como pode ajudar com os eventos ou reservas.

"""
# Lista de modelos por ordem de preferência
modelos = [
    "gemini-flash-latest",   # Sempre usa o modelo rápido mais estável
    "gemini-3.7-flash",      # Alternativa muito rápida e menos disputada que a 3.8
    "gemini-3.5-flash-lite", # Ultra leve e quase nunca fica sobrecarregado
    "gemini-4-hydrogen"      # Ótima opção da geração 4 para testar
]

# Formato esperado da mensagem vinda do site
class MensagemSite(BaseModel):
    pergunta: str
    historico: list = [] # O site pode enviar as mensagens anteriores para manter o contexto

@app.post("/chat")
async def responder_usuario(dados: MensagemSite):
    # Monta o contexto com o histórico + nova pergunta
    conteudo = dados.historico + [dados.pergunta]
    
    for modelo_atual in modelos:
        try:
            resposta = client.models.generate_content(
                model=modelo_atual,
                contents=conteudo,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=0.3, # Temperatura baixa = respostas mais fiéis às regras e menos "criativas/inventadas"
                )
            )
            return {"resposta": resposta.text, "modelo_usado": modelo_atual}
        except APIError:
            continue
            
    return {"resposta": "Nosso sistema está com alto volume de acessos agora. Por favor, tente novamente em instantes."}
