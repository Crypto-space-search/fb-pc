# ================== IMPORTS 1 ==================
import time
import random
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from colorama import Fore, Style, init
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

init(autoreset=True)

# ================== GLOBALS 2 ==================
stats = {
    "total": 0,
    "success": 0,
    "no_id": 0,
    "no_sms": 0,
    "error": 0
}
lock = Lock()
HEADLESS = False  # True = headless, False = browser visible (PC debug)

# ================== BANNER 3 ==================
def banner():
    os.system("cls" if os.name == "nt" else "clear")
    print(Fore.RED + Style.BRIGHT + r"""
 ███╗   ██╗ ██████╗      ███████╗██████╗  ██████╗ ██████╗ ████████╗
 ████╗  ██║██╔════╝      ██╔════╝██╔══██╗██╔═══██╗██╔══██╗╚══██╔══╝
 ██╔██╗ ██║██║  ███╗     ███████╗██████╔╝██║   ██║██████╔╝   ██║
 ██║╚██╗██║██║   ██║     ╚════██║██╔═══╝ ██║   ██║██╔══██╗   ██║
 ██║ ╚████║╚██████╔╝     ███████║██║     ╚██████╔╝██║  ██║   ██║
 ╚═╝  ╚═══╝ ╚═════╝      ╚══════╝╚═╝      ╚═════╝ ╚═╝  ╚═╝   ╚═╝
    """)

    print(Fore.MAGENTA + Style.BRIGHT + "        >>> FB REST TOOLS v1.0 PHONE CLONE <<<")
    print(Fore.CYAN + "=" * 60)
    print(Fore.YELLOW + Style.BRIGHT + " Developer : NG_SPORT | TELEGRAM : @ng_sport_helpline")
    print(Fore.CYAN + "=" * 60)
    print(Fore.WHITE + Style.BRIGHT + " [ LIVE REPORT ]")
    print(
        f" {Fore.BLUE}Total: {stats['total']} | "
        f"{Fore.GREEN}Sent: {stats['success']} | "
        f"{Fore.RED}No ID: {stats['no_id']}"
    )
    print(
        f" {Fore.YELLOW}No SMS: {stats['no_sms']} | "
        f"{Fore.MAGENTA}Error: {stats['error']}"
    )
    print(Fore.CYAN + "=" * 60 + "\n")

# ================== HELPERS 4 ==================
def load_data(filename):
    if not os.path.exists(filename):
        return []
    with open(filename, "r", encoding="utf-8") as f:
        return [x.strip() for x in f if x.strip()]

# ================== SELENIUM SETUP 5 ==================
def setup_chrome():
    options = Options()

    if HEADLESS:
        options.add_argument("--headless=new")

    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-software-rasterizer")

    # ===== AUTO DETECT : PC vs TERMUX =====
    if os.name == "nt" or (os.name == "posix" and not os.path.exists("/data/data/com.termux")):
        # -------- PC / LAPTOP --------
        driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()),
            options=options
        )
    else:
        # -------- ANDROID / TERMUX --------
        options.binary_location = "/data/data/com.termux/files/usr/bin/chromium"
        driver = webdriver.Chrome(
            service=Service("/data/data/com.termux/files/usr/bin/chromedriver"),
            options=options
        )

    return driver

# ================== CORE PROCESS 6 (FINAL ANDROID + PC SAFE) ==================
log_count = 0  # global counter for logs
lock = Lock()   # multi-thread safe

def log_event(msg, color=Fore.WHITE):
    """Thread-safe numbered and colored log"""
    global log_count
    with lock:
        log_count += 1
        print(f"{color}[{log_count}] {msg}{Style.RESET_ALL}")

def process_number(any_number):
    driver = None
    try:
        driver = setup_chrome()
        driver.get("https://m.facebook.com/login/identify/?ctx=recover&ars=royal_blue_bar&from_login_screen=0")

        # -------- INPUT NUMBER --------
        input_field = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (By.XPATH, "//input[@placeholder='Email address or mobile number']")
            )
        )
        input_field.clear()
        input_field.send_keys(any_number)

        # -------- CLICK SEARCH --------
        search_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Search')]"))
        )
        search_button.click()
        time.sleep(3)
        log_event(f"{any_number} : Processing", Fore.YELLOW)

        page_text = driver.page_source

        # -------- MULTIPLE ACCOUNT / THIS IS MY ACCOUNT --------
        if "These accounts matched your search" in page_text or "This is my account" in page_text:
            try:
                iframes = driver.find_elements(By.TAG_NAME, "iframe")
                for iframe in iframes:
                    try:
                        driver.switch_to.frame(iframe)
                        if "This is my account" in driver.page_source:
                            break
                        driver.switch_to.default_content()
                    except:
                        driver.switch_to.default_content()

                first_account_btn = WebDriverWait(driver, 30).until(
                    EC.visibility_of_element_located((
                        By.XPATH, "//*[normalize-space(text())='This is my account']"
                    ))
                )
                first_account_btn.click()
                # log_event(f"{any_number} : 'This is my account' clicked", Fore.CYAN)  # optional hide
                time.sleep(3)
                driver.switch_to.default_content()
                page_text = driver.page_source
            except Exception as e:
                log_event(f"{any_number} : 'This is my account' failed -> {e}", Fore.RED)
                with lock:
                    stats["error"] += 1
                return

        # -------- NO SEARCH RESULTS --------
        if "No search results" in page_text:
            log_event(f"{any_number} : Invalid Account", Fore.RED)
            with lock:
                stats["no_id"] += 1

        # -------- SEND CODE / OTP OPTIONS --------
        elif any(x in page_text for x in ["Send code via SMS", "We can send a login code to:", "Try another way"]):
            try:
                # Try another way button (if exists)
                try:
                    try_another_btn = driver.find_element(By.XPATH, "//a[contains(text(),'Try another way')]")
                    driver.execute_script("arguments[0].click();", try_another_btn)
                    # log_event(f"{any_number} : 'Try another way' clicked", Fore.CYAN)  # optional hide
                    time.sleep(1)
                    page_text = driver.page_source
                except:
                    pass  # no such button

                # Select SMS option if not selected
                sms_option = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((
                        By.XPATH, "//label[contains(.,'Send code via SMS')]//input"
                    ))
                )
                if not sms_option.is_selected():
                    driver.execute_script("arguments[0].click();", sms_option)

                # Click Continue
                continue_btn = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(.,'Continue')]"))
                )
                driver.execute_script("arguments[0].click();", continue_btn)
                # log_event(f"{any_number} : Continue clicked", Fore.CYAN)  # optional hide

                # -------- 5 SECOND WAIT + SMS DETECT --------
                time.sleep(3)
                page_text = driver.page_source
                if "Please check your phone for a text message" in page_text or "Your code is" in page_text:
                    with lock:
                        stats["success"] += 1
                    with open("success_sent.txt", "a", encoding="utf-8") as f:
                        f.write(any_number + "\n")
                    log_event(f"{any_number} :Success", Fore.GREEN)

            except Exception as e:
                log_event(f"{any_number} : SMS / Continue failed -> {e}", Fore.RED)
                with lock:
                    stats["error"] += 1

        # -------- ALREADY IN OTP STEP --------
        elif "Enter security code" in page_text:
            with lock:
                stats["success"] += 1
            with open("success_sent.txt", "a", encoding="utf-8") as f:
                f.write(any_number + "\n")
            log_event(f"{any_number} : Already in OTP step", Fore.GREEN)

        # -------- UNKNOWN PAGE --------
        else:
            log_event(f"{any_number} : Unknown page layout", Fore.RED)
            with lock:
                stats["error"] += 1

    except Exception as e:
        log_event(f"{any_number} : Exception -> {e}", Fore.RED)
        with lock:
            stats["error"] += 1

    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass

# ================== MAIN 7 ==================
def main():
    banner()
    numbers = load_data("numbers.txt")
    if not numbers:
        print(Fore.RED + "numbers.txt ফাঁকা বা নেই!")
        return

    stats["total"] = len(numbers)

    try:
        threads = int(input(Fore.WHITE + "Enter Threads (5-10): "))
        threads = max(1, min(threads, 10))
    except:
        threads = 3

    global HEADLESS
    choice = input("ENTER{y} (y/n): ").lower()
    HEADLESS = True if choice == "y" else False

    print(Fore.CYAN + "\nStarting...\n")

    start_time = time.time()  # << START TIMER

    with ThreadPoolExecutor(max_workers=threads) as executor:
        for num in numbers:
            executor.submit(process_number, num)

    time.sleep(2)
    banner()  # Optional: show final stats again

    # =================== CLEAN SUMMARY ===================
    end_time = time.time()
    elapsed = end_time - start_time
    hours = int(elapsed // 3600)
    minutes = int((elapsed % 3600) // 60)
    seconds = int(elapsed % 60)

    print(Fore.CYAN + "=" * 60)
    print(Fore.GREEN + Style.BRIGHT + f"ALL CLEAR | Time Taken: {hours}h {minutes}m {seconds}s")
    print(Fore.CYAN + "=" * 60)

    input("Press Enter to exit...")

# ================== ENTRY 8 ==================
if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Fatal Error: {e}")
    input("\nPress Enter to exit...")
