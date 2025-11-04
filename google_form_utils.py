"""
Módulo de Utilidades (Ferramentas) para Google Forms.

Contém as funções reutilizáveis para configurar o Selenium,
descobrir IDs de campos e preencher formulários.

Este arquivo NÃO deve ser executado diretamente.
Ele deve ser importado por outro script (ex: main_bot.py).
"""

import time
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
    """
    Configura e inicializa o WebDriver do Chrome.
    Pode ser iniciado em modo 'headless' (invisível) ou normal.
    """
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

def descobrir_ids_do_form(form_url: str) -> list:
    """
    FASE 1: Abre um driver invisível para descobrir os IDs e as
    perguntas associadas.
    Retorna uma lista de tuplas: [(id_entry, texto_pergunta), ...]
    """
    print("\n--- FASE 1: DESCOBRINDO IDs DO FORMULÁRIO ---")
    driver = configurar_driver(headless=True)
    if driver is None:
        return []

    ids_encontrados = []
    try:
        print(f"Abrindo URL em modo invisível: {form_url}")
        driver.get(form_url)
        print("Aguardando 5 segundos para a página carregar...")
        time.sleep(5)

        print("Procurando por todos os campos 'entry.'...")
        elementos = driver.find_elements(By.XPATH, "//*[starts-with(@name, 'entry.')]")
        
        if not elementos:
            print("NENHUM ID 'entry.' foi encontrado.")
            return []

        for el in elementos:
            entry_id = el.get_attribute('name')
            try:
                pergunta_div = el.find_element(By.XPATH, "../../../..")
                texto_pergunta = pergunta_div.text.split('\n')[0].strip()
                if not texto_pergunta:
                     texto_pergunta = f"(Pergunta para {entry_id})"
            except NoSuchElementException:
                texto_pergunta = f"(Pergunta para {entry_id})"
            
            ids_encontrados.append((entry_id, texto_pergunta))
            print(f"  -> ID encontrado: {entry_id} (Pergunta: '{texto_pergunta}')")

    except Exception as e:
        print(f"Ocorreu um erro ao procurar elementos: {e}")
    finally:
        if driver:
            driver.quit()
            
    return ids_encontrados

def preencher_e_enviar(form_url: str, dados_para_enviar: dict):
    """
    FASE 3: Abre um driver visível, preenche com os dados coletados
    e envia o formulário.
    """
    print("\n--- FASE 3: PREENCHENDO O FORMULÁRIO ---")
    driver = configurar_driver(headless=False)
    if driver is None:
        return
        
    wait = WebDriverWait(driver, 20)
    
    try:
        print(f"Navegando para: {form_url}")
        driver.get(form_url)
        time.sleep(2)

        # Lidar com o Banner de Cookies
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
            pass

        # Preencher os campos
        print("\nIniciando preenchimento dos campos...")
        
        for entry_id, valor in dados_para_enviar.items():
            print(f" -> Preenchendo: '{valor}' (no campo {entry_id})")
            try:
                xpath_campo = f"//*[@name='{entry_id}']"
                campo_el = wait.until(EC.presence_of_element_located((By.XPATH, xpath_campo)))
                driver.execute_script("arguments[0].value = arguments[1];", campo_el, valor)
            except TimeoutException:
                print(f"  [ERRO GRAVE] O campo com ID '{entry_id}' não foi encontrado na página.")
                raise
                
        time.sleep(0.5)

        # Enviar o formulário
        print("\nPreenchimento concluído. Tentando enviar...")
        botao_enviar = wait.until(EC.element_to_be_clickable((By.XPATH, XPATH_BOTAO_ENVIAR)))
        driver.execute_script("arguments[0].scrollIntoView(true);", botao_enviar)
        time.sleep(0.2)
        print(" -> Clicando em 'Enviar'...")
        driver.execute_script("arguments[0].click();", botao_enviar)

        print(" -> Aguardando confirmação de envio...")
        wait.until(EC.url_contains("formResponse"))
        
        print("\n" + "="*40)
        print(" ✅ FORMULÁRIO ENVIADO COM SUCESSO! ".center(40))
        print("="*40)

    except TimeoutException:
        print("\n[ERRO FATAL] Tempo esgotado. O script não encontrou um elemento.")
    except Exception as e:
        print(f"\n[ERRO FATAL] Ocorreu um erro inesperado: {e}")
    
    finally:
        print("\nFechando o navegador em 5 segundos...")
        time.sleep(5)
        if driver:
            driver.quit()