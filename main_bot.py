"""
Script Principal (Executável) para o Bot Dinâmico.

Orquestra o processo:
1. Importa as ferramentas do 'google_form_utils.py'.
2. Pergunta ao usuário a URL (Fase 1).
3. Chama a função de descoberta de IDs.
4. Pergunta ao usuário os dados (Fase 2).
5. Chama a função de preenchimento (Fase 3).
"""

import sys

# Tenta importar as funções do nosso outro arquivo (.py)
try:
    from google_form_utils import (
        descobrir_ids_do_form, 
        preencher_e_enviar
    )
except ImportError:
    print("[ERRO FATAL] Não foi possível encontrar o arquivo 'google_form_utils.py'.")
    print("Certifique-se de que os arquivos 'main_bot.py' e 'google_form_utils.py' estão na mesma pasta.")
    sys.exit(1)


def main():
    """
    Função principal que orquestra todo o processo.
    """
    print("--- Iniciando Bot de Preenchimento Dinâmico ---")
    
    # 1. Obter a URL do usuário
    form_url = input("Por favor, cole o link do Google Form e pressione Enter:\n> ")
    if not form_url.startswith("http"):
        print("[ERRO] URL inválida. O script será encerrado.")
        sys.exit(1)

    # FASE 1: DESCOBERTA (chama a função importada)
    ids_encontrados = descobrir_ids_do_form(form_url)
    
    if not ids_encontrados:
        print("\nNenhum campo de formulário foi encontrado. Encerrando.")
        sys.exit(1)
        
    # FASE 2: COLETA INTERATIVA DE DADOS
    print("\n--- FASE 2: COLETANDO DADOS PARA PREENCHIMENTO ---")
    dados_para_enviar = {}
    for entry_id, pergunta in ids_encontrados:
        print(f"\nPergunta: {pergunta}")
        valor = input(f"  > Insira o valor para este campo: ")
        dados_para_enviar[entry_id] = valor
        
    print("\nColeta de dados concluída.")
    
    # FASE 3: PREENCHIMENTO (chama a função importada)
    preencher_e_enviar(form_url, dados_para_enviar)
    
    print("\nScript finalizado.")


# Ponto de entrada padrão: só executa 'main()' se este for o arquivo rodado
if __name__ == "__main__":
    main()