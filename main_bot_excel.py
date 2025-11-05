"""
Script Principal (Executável) para o Bot Dinâmico com Excel.

Orquestra o processo:
1. Pergunta a URL do Forms e o caminho da Planilha.
2. FASE 1: Descobre os campos do Forms (ex: "Nome", "Email").
3. FASE 2: Carrega a planilha e verifica se ela tem as colunas
   correspondentes (ex: coluna "Nome", coluna "Email").
4. Prepara os dados.
5. FASE 3: Envia TODOS os dados da planilha em lote.
"""

import sys
import pandas as pd
from tkinter import Tk, filedialog

# Tenta importar as funções do nosso outro arquivo (.py)
try:
    from google_form_utils import (
        descobrir_ids_do_form, 
        carregar_dados_excel,
        preencher_em_lote
    )
except ImportError:
    print("[ERRO FATAL] Não foi possível encontrar o arquivo 'google_form_utils.py'.")
    print("Certifique-se de que os arquivos 'main_bot_excel.py' e 'google_form_utils.py' estão na mesma pasta.")
    sys.exit(1)

def selecionar_arquivo_excel() -> str | None:
    """
    Abre uma janela de diálogo para o usuário selecionar a planilha Excel.
    """
    print("Abrindo janela para seleção da planilha de dados...")
    root = Tk()
    root.withdraw()
    
    caminho_arquivo = filedialog.askopenfilename(
        title="Selecione a planilha de DADOS",
        filetypes=[("Planilhas Excel", "*.xlsx *.xls")]
    )
    root.destroy()
    return caminho_arquivo if caminho_arquivo else None

def validar_colunas(mapa_pergunta_id: dict, colunas_planilha: list) -> bool:
    """
    Verifica se todas as perguntas do formulário existem
    como colunas na planilha.
    """
    print("\n--- FASE 2: VALIDANDO DADOS ---")
    print("Verificando correspondência entre Formulário e Planilha...")
    
    colunas_necessarias = list(mapa_pergunta_id.keys())
    print(f"Perguntas necessárias do formulário: {colunas_necessarias}")
    colunas_faltando = []
    
    for pergunta in colunas_necessarias:
        if pergunta not in colunas_planilha:
            colunas_faltando.append(pergunta)
            
    if not colunas_faltando:
        print(" -> SUCESSO! Todas as perguntas do formulário foram encontradas na planilha.")
        return True
    
    print("\n[ERRO DE VALIDAÇÃO] Não foi possível continuar.")
    print("As seguintes perguntas do formulário NÃO foram encontradas")
    print("como colunas na sua planilha Excel:")
    for col in colunas_faltando:
        print(f"  - '{col}'")
    print("\nAtenção: Os nomes devem ser IDÊNTICOS (maiúsculas/minúsculas importam).")
    return False

def preparar_dados_para_envio(df: pd.DataFrame, mapa_pergunta_id: dict) -> list:
    """
    Transforma o DataFrame do pandas em uma lista de dicionários
    pronta para a função de preenchimento.
    """
    print("\nPreparando dados para envio...")
    
    lista_de_dados = []
    colunas_necessarias = list(mapa_pergunta_id.keys())
    
    # Filtra o DataFrame para ter apenas as colunas que o formulário usa
    df_filtrado = df[colunas_necessarias]
    
    # Converte o DataFrame para uma lista de dicionários (orientados por linha)
    # Ex: [ {'Nome': 'Ana', 'Email': 'ana@...'}, {'Nome': 'Bruno', ...} ]
    registros = df_filtrado.to_dict('records')
    print(f" -> {len(registros)} registros encontrados na planilha.")
    for linha in registros:
        print(f"    - {linha}")
    
    # Traduz os nomes das colunas (ex: "Nome") para os IDs (ex: "entry.123")
    for linha in registros:
        dados_para_linha_atual = {}
        for pergunta, valor in linha.items():
            entry_id = mapa_pergunta_id[pergunta]
            dados_para_linha_atual[entry_id] = valor
        
        lista_de_dados.append(dados_para_linha_atual)
        
    print(f" -> {len(lista_de_dados)} registros prontos para envio.")
    return lista_de_dados

def main():
    """
    Função principal que orquestra todo o processo.
    """
    print("--- Iniciando Bot Dinâmico (Excel para Forms) ---")
    
    # 1. Obter a URL do usuário
    form_url = input("Por favor, cole o link do Google Form e pressione Enter:\n> ")
    if not form_url.startswith("http"):
        print("[ERRO] URL inválida. O script será encerrado.")
        sys.exit(1)
        
    # 2. Obter a Planilha
    caminho_excel = selecionar_arquivo_excel()
    if not caminho_excel:
        print("[ERRO] Nenhuma planilha selecionada. Encerrando.")
        sys.exit(1)

    # FASE 1: DESCOBERTA (chama a função importada)
    mapa_pergunta_id = descobrir_ids_do_form(form_url)
    if not mapa_pergunta_id:
        print("\nNenhum campo de formulário foi encontrado. Encerrando.")
        sys.exit(1)
        
    # FASE 2: CARREGAR DADOS E VALIDAR
    df_dados = carregar_dados_excel(caminho_excel)
    if df_dados is None:
        sys.exit(1) # Erro na leitura
        
    # Validação Cruzada (o passo mais importante)
    colunas_planilha = list(df_dados.columns)
    if not validar_colunas(mapa_pergunta_id, colunas_planilha):
        sys.exit(1) # Erro na validação

    # FASE 2.5: PREPARAR DADOS
    lista_de_dados = preparar_dados_para_envio(df_dados, mapa_pergunta_id)
    if not lista_de_dados:
        print("[ERRO] Nenhum dado foi preparado para envio.")
        sys.exit(1)
    
    # FASE 3: PREENCHIMENTO (chama a função importada)
    preencher_em_lote(form_url, lista_de_dados)
    
    print("\nScript finalizado.")

# Ponto de entrada padrão
if __name__ == "__main__":
    main()