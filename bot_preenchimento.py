"""
Script de Preenchimento Único para Google Forms.

Este bot solicita uma URL, abre o navegador, preenche os campos
com dados de teste pré-definidos e envia o formulário uma vez.

Dependências: selenium, webdriver-manager
"""

import sys
import time

# Imports do Selenium
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

# Gerenciador automático do ChromeDriver
from webdriver_manager.chrome import ChromeDriverManager

# --- 1. CONFIGURAÇÃO DE DADOS DE TESTE ---
# !! ATENÇÃO !!
# Se você usar um formulário DIFERENTE, você deve atualizar
# as CHAVES (entry.xxx) e os VALORES deste dicionário.
# (Use o script 'descobrir_ids.py' para achar os IDs de um novo form)

TEST_DATA = {
    # ID do Campo (Chave) : Valor a preencher
    "entry.933801774": "Nome Teste Automático",
    "entry.217636839": "bot-teste@email.com",
    "entry.892224410": "999998888",
    "entry.1753601303": "30",
    "entry.679336687": "Cidade Teste (Bot)"
}

# --- 2. CONFIGURAÇÃO DOS SELETORES ---
# XPath para o botão de envio (multi-idioma)
XPATH_BOTAO_ENVIAR = "//span[normalize-space()='Enviar' or normalize-space()='Submit']"
# ----------------------------------------


def configurar_driver() -> webdriver.Chrome:
    """
    Configura e inicializa o WebDriver do Chrome usando o webdriver-manager.
    """
    print("Configurando o WebDriver do Chrome...")
    try:
        servico = Service(ChromeDriverManager().install())
        
        opcoes = webdriver.ChromeOptions()
        opcoes.add_argument("--start-maximized") # Inicia maximizado
        opcoes.add_experimental_option('excludeSwitches', ['enable-logging']) # Limpa o log
        
        driver = webdriver.Chrome(service=servico, options=opcoes)
        print("WebDriver iniciado com sucesso.")
        return driver
    except Exception as e:
        print(f"[ERRO FATAL] Não foi possível iniciar o WebDriver: {e}")
        return None

def main():
    """
    Função principal que orquestra todo o processo.
    """
    print("--- Iniciando Bot de Preenchimento Único ---")
    
    # 1. Obter a URL do usuário
    form_url = input("Por favor, cole o link do Google Form e pressione Enter:\n> ")
    
    if not form_url.startswith("http"):
        print("[ERRO] URL inválida. O script será encerrado.")
        sys.exit(1)

    # 2. Configurar Navegador
    driver = configurar_driver()
    if driver is None:
        sys.exit(1)
        
    # Define um tempo de espera global (20 segundos)
    wait = WebDriverWait(driver, 20)
    
    # 3. Executar o preenchimento
    try:
        print(f"Navegando para: {form_url}")
        driver.get(form_url)
        time.sleep(2) # Pausa para o JavaScript carregar

        # 3.1. Lidar com o Banner de Cookies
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

        # 3.2. Preencher os campos (usando o método JavaScript)
        print("\nIniciando preenchimento dos campos...")
        
        for entry_id, valor in TEST_DATA.items():
            print(f" -> Preenchendo: {entry_id} com valor '{valor}'")
            try:
                xpath_campo = f"//*[@name='{entry_id}']"
                campo_el = wait.until(EC.presence_of_element_located((By.XPATH, xpath_campo)))
                driver.execute_script("arguments[0].value = arguments[1];", campo_el, valor)
            except TimeoutException:
                print(f"  [ERRO GRAVE] O campo com ID '{entry_id}' não foi encontrado na página.")
                print("    Verifique se a URL está correta e se os IDs no 'TEST_DATA' estão corretos.")
                raise # Joga o erro para o 'except' principal
                
        time.sleep(0.5)

        # 3.3. Enviar o formulário
        print("\nPreenchimento concluído. Tentando enviar...")
        botao_enviar = wait.until(EC.element_to_be_clickable((By.XPATH, XPATH_BOTAO_ENVIAR)))
        
        driver.execute_script("arguments[0].scrollIntoView(true);", botao_enviar)
        time.sleep(0.2)
        
        print(" -> Clicando em 'Enviar'...")
        driver.execute_script("arguments[0].click();", botao_enviar)

        # 3.4. Aguardar confirmação
        print(" -> Aguardando confirmação de envio...")
        wait.until(EC.url_contains("formResponse"))
        
        print("\n" + "="*40)
        print(" ✅ FORMULÁRIO ENVIADO COM SUCESSO! ".center(40))
        print("="*40)

    except TimeoutException:
        print("\n[ERRO FATAL] Tempo esgotado. O script não encontrou um elemento.")
        print("  -> Verifique sua conexão com a internet.")
        print("  -> Se o erro foi ao preencher, confirme se os IDs em 'TEST_DATA' estão corretos para a URL informada.")
    except Exception as e:
        print(f"\n[ERRO FATAL] Ocorreu um erro inesperado: {e}")
    
    finally:
        # 4. Fechar o navegador
        print("\nFechando o navegador em 5 segundos...")
        time.sleep(5)
        if 'driver' in locals() and driver:
            driver.quit()
        print("Script finalizado.")

# Ponto de entrada padrão
if __name__ == "__main__":
    main()