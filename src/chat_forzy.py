"""Assistente integrado no terminal.

Uso: python -m src.chat_forzy --motor 10 --instante "2026-01-01 18:24"
Comandos: uma pergunta; 'laudo' (mostra o resultado dos modelos); 'decisao TRACE_ID aceitou|rejeitou|escalou'; 'sair'.
"""

import argparse
import os
import secrets
from pathlib import Path

from motor_pln.governanca import AcessoNegado, AuditoriaAssistente
from motor_pln.rag import IndiceVetorial, SeletorQwen
from src.ponte import PERFIL_PADRAO, criar_assistente, texto_laudo

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--motor", type=int, required=True, help="motor_id do motor.db (1 a 20)")
    parser.add_argument("--instante", required=True, help='instante da análise, ex.: "2026-01-01 18:24"')
    parser.add_argument("--perfil", default=PERFIL_PADRAO)
    args = parser.parse_args()
    pasta = ROOT / "tmp"
    pasta.mkdir(exist_ok=True)
    chave = os.environ.get("MOTOR_PLN_AUDIT_KEY")
    auditoria = AuditoriaAssistente(str(pasta / "auditoria.sqlite3"),
                                    chave.encode("utf-8") if chave else secrets.token_bytes(32))
    try:
        print("Carregando modelos (embeddings e Qwen)...")
        chat = criar_assistente(IndiceVetorial(), SeletorQwen(), args.motor, args.instante,
                                auditoria=auditoria, perfil=args.perfil)
        print(f"Motor {chat.ativo} ({chat.laudo['fabricante']}) · perfil {args.perfil}")
        print(texto_laudo(chat.laudo))
        print("Digite uma pergunta, 'laudo', 'decisao TRACE_ID aceitou|rejeitou|escalou' ou 'sair'.")
        while True:
            try:
                pergunta = input("\nOperador › ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if pergunta.lower() == "sair":
                break
            if pergunta.lower() == "laudo":
                print(texto_laudo(chat.laudo))
                continue
            if pergunta.startswith("decisao "):
                try:
                    _, trace_id, decisao = pergunta.split()
                    chat.decidir(trace_id, decisao)
                    print("Decisão registrada.")
                except (ValueError, AcessoNegado) as erro:
                    print(f"Decisão recusada. {erro}")
                continue
            print(chat.perguntar(pergunta).formatar())
    except AcessoNegado as erro:
        parser.exit(2, f"{erro}\n")
    finally:
        auditoria.close()


if __name__ == "__main__":
    main()
