"""
Módulo de Utilidades (Ferramentas) para Google Forms e Excel.

Contém as funções reutilizáveis para configurar o Selenium,
descobrir IDs, ler planilhas e preencher formulários.
"""

import time
import sys
import pandas as pd  # <-- NOVO
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

# Constante de XPath usada pela função de preenchimento
XPATH_BOTAO_ENVIAR = "//span[normalize-space()='Enviar' or normalize-space()='Submit']"


def configurar_driver(headless: bool = False) -> webdriver.Chrome | None:
    """Configura e inicializa o WebDriver do Chrome."""
    print(f"Configurando WebDriver (Headless: {headless})...")
    try:
        servico = Service(ChromeDriverManager().install())
        opcoes = webdriver.ChromeOptions()
        opcoes.add_experimental_option('excludeSwitches', ['enable-logging'])
        
        if headless:
            opcoes.add_argument("--headless")
            opcoes.add_argument("--window-size=1920,1080")
        else:
            opcoes.add_argument("--start-maximized")

        driver = webdriver.Chrome(service=servico, options=opcoes)
        return driver
    except Exception as e:
        print(f"[ERRO FATAL] Não foi possível iniciar o WebDriver: {e}")
        return None

def carregar_dados_excel(arquivo_excel: str) -> pd.DataFrame | None:
    """
    (NOVA FUNÇÃO)
    Lê o arquivo Excel e retorna um DataFrame.
    """
    print(f"\nLendo planilha: {arquivo_excel}")
    try:
        df = pd.read_excel(arquivo_excel, engine='openpyxl')
        if df.empty:
            print("[ERRO] A planilha está vazia.")
            return None
            
        print(f"Planilha lida com sucesso. {len(df)} registros encontrados.")
        # Limpa espaços em branco dos nomes das colunas
        df.columns = df.columns.str.strip()
        return df
    except FileNotFoundError:
        print(f"[ERRO FATAL] O arquivo '{arquivo_excel}' não foi encontrado.")
        return None
    except Exception as e:
        print(f"[ERRO FATAL] Ocorreu um erro ao ler a planilha: {e}")
        return None

def descobrir_ids_do_form(form_url: str) -> dict:
    """
    FASE 1: Descobre os IDs e as perguntas.
    Retorna um dicionário: { 'Texto da Pergunta': 'id_entry', ... }
    """
    print("\n--- FASE 1: DESCOBRINDO IDs DO FORMULÁRIO ---")
    driver = configurar_driver(headless=True)
    if driver is None:
        return {}

    mapa_pergunta_id = {}
    try:
        print(f"Abrindo URL em modo invisível: {form_url}")
        driver.get(form_url)
        print("Aguardando 5 segundos para a página carregar...")
        time.sleep(5)

        print("Procurando por todos os campos 'entry.'...")
        elementos = driver.find_elements(By.XPATH, "//*[starts-with(@name, 'entry.')]")
        
        if not elementos:
            print("NENHUM ID 'entry.' foi encontrado.")
            return {}

        for el in elementos:
            entry_id = el.get_attribute('name')
            try:
                pergunta_div = el.find_element(By.XPATH, "../../../..")
                texto_pergunta = pergunta_div.text.split('\n')[0].strip()
                # Remove o '*' se a pergunta for obrigatória
                texto_pergunta_limpa = texto_pergunta.replace('*', '').strip() 

                if not texto_pergunta_limpa:
                     texto_pergunta_limpa = f"ID_{entry_id}" # Fallback
                
                print(f"  -> ID: {entry_id} (Pergunta: '{texto_pergunta_limpa}')")
                mapa_pergunta_id[texto_pergunta_limpa] = entry_id

            except NoSuchElementException:
                pass # Ignora elementos que não têm pergunta
            
    except Exception as e:
        print(f"Ocorreu um erro ao procurar elementos: {e}")
    finally:
        if driver:
            driver.quit()
            
    return mapa_pergunta_id

def preencher_em_lote(form_url: str, lista_de_dados_para_enviar: list):
    """
    FASE 3: Abre um driver visível e envia todos os dados em lote,
    um por um, na mesma sessão do navegador.
    """
    print(f"\n--- FASE 3: PREENCHENDO O FORMULÁRIO ({len(lista_de_dados_para_enviar)} registros) ---")
    driver = configurar_driver(headless=False)
    if driver is None:
        return
        
    wait = WebDriverWait(driver, 20) # Espera longa
    sucessos = 0
    falhas = 0

    for i, dados_registro in enumerate(lista_de_dados_para_enviar):
        print(f"\nProcessando Registro {i+1} de {len(lista_de_dados_para_enviar)}...")
        try:
            # (RE-NAVEGA) Vai para o formulário limpo a cada loop
            driver.get(form_url)
            time.sleep(0.5) # Pausa mínima

            # Lidar com o Banner de Cookies (só na primeira vez)
            if i == 0:
                try:
                    print(" -> Procurando por banner de cookies...")
                    wait_curto = WebDriverWait(driver, 3)
                    xpath_rejeitar = "//span[normalize-space()='Rejeitar tudo' or normalize-space()='Reject all']"
                    botao_rejeitar = wait_curto.until(EC.element_to_be_clickable((By.XPATH, xpath_rejeitar)))
                    print(" -> Banner encontrado. Clicando em 'Rejeitar tudo'...")
                    botao_rejeitar.click()
                    time.sleep(1)
                except TimeoutException:
                    print(" -> Banner de cookies não encontrado. Continuando...")

            # Preencher os campos
            for entry_id, valor in dados_registro.items():
                xpath_campo = f"//*[@name='{entry_id}']"
                campo_el = wait.until(EC.presence_of_element_located((By.XPATH, xpath_campo)))
                # Usa 'str(valor)' para garantir compatibilidade
                driver.execute_script("arguments[0].value = arguments[1];", campo_el, str(valor))
            
            time.sleep(0.2)

            # Enviar o formulário
            botao_enviar = wait.until(EC.element_to_be_clickable((By.XPATH, XPATH_BOTAO_ENVIAR)))
            driver.execute_script("arguments[0].scrollIntoView(true);", botao_enviar)
            driver.execute_script("arguments[0].click();", botao_enviar)

            # Aguardar confirmação
            wait.until(EC.url_contains("formResponse"))
            print(f"  -> Registro {i+1} ENVIADO COM SUCESSO.")
            sucessos += 1

        except TimeoutException:
            print(f"  -> [ERRO] Tempo esgotado ao enviar Registro {i+1}. Pulando...")
            falhas += 1
        except Exception as e:
            print(f"  -> [ERRO] Ocorreu um erro inesperado no Registro {i+1}: {e}")
            falhas += 1
    
    # Resumo final
    print("\n" + "="*40)
    print(" ✅ PREENCHIMENTO EM LOTE CONCLUÍDO! ".center(40))
    print(f"  Registros Enviados: {sucessos}")
    print(f"  Registros com Falha: {falhas}")
    print("="*40)

    print("\nFechando o navegador em 5 segundos...")
    time.sleep(5)
    if driver:
        driver.quit()