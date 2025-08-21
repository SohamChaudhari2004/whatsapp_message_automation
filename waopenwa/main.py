# import argparse
# import os
# import time
# import re
# import pandas as pd
# from urllib.parse import quote

# from selenium import webdriver
# from selenium.webdriver.common.by import By
# from selenium.webdriver.common.keys import Keys
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC

# # Optional: Auto-install chromedriver if missing
# try:
#     import chromedriver_autoinstaller
#     chromedriver_autoinstaller.install()
# except Exception:
#     pass


# # -------------------------------
# # Helpers
# # -------------------------------
# def sanitize_number(num: str, default_cc: str = "") -> str:
#     """Keep only digits; prefix with country code if missing."""
#     digits = re.sub(r"\D", "", str(num))
#     if not digits:
#         return ""
#     if default_cc and not digits.startswith(default_cc):
#         return default_cc + digits
#     return digits


# def fill_template(tpl: str, row: dict) -> str:
#     try:
#         return tpl.format(**row)
#     except KeyError:
#         return tpl


# def build_driver(profile_dir: str = "") -> webdriver.Chrome:
#     options = webdriver.ChromeOptions()
#     if profile_dir:
#         options.add_argument(f"--user-data-dir={os.path.abspath(profile_dir)}")
#         options.add_argument("--profile-directory=Default")
#     options.add_argument("--start-maximized")
#     options.add_argument("--disable-notifications")
#     options.add_argument("--disable-extensions")
#     options.add_argument("--remote-debugging-port=9222")
#     options.add_argument("--disable-dev-shm-usage")
#     options.add_argument("--no-sandbox")
#     options.add_experimental_option("excludeSwitches", ["enable-logging"])
#     return webdriver.Chrome(options=options)


# def wait_for_logged_in(driver: webdriver.Chrome, timeout=300):
#     WebDriverWait(driver, timeout).until(
#         EC.any_of(
#             EC.presence_of_element_located((By.XPATH, "//*[@data-testid='chat-list-search']")),
#             EC.presence_of_element_located((By.XPATH, "//div[@role='textbox' and @contenteditable='true']"))
#         )
#     )


# def wait_for_chat_ready(driver: webdriver.Chrome, timeout=30):
#     """Wait for chat to fully load and return the message textbox."""
#     WebDriverWait(driver, timeout).until(
#         EC.presence_of_element_located((By.XPATH, "//header//*[ @title or @data-testid='conversation-info-header-chat-title' ]"))
#     )
#     return WebDriverWait(driver, timeout).until(
#         EC.presence_of_element_located((By.XPATH, "//div[@role='textbox' and @contenteditable='true']"))
#     )


# def send_message(driver, number, message, delay_between_msgs):
#     """Send a message by typing it and clicking Send button or pressing Enter."""
#     url = f"https://web.whatsapp.com/send?phone={number}&text&app_absent=0"
#     driver.get(url)

#     try:
#         textbox = wait_for_chat_ready(driver, timeout=40)
#     except:
#         return False, "chat_not_loaded"

#     try:
#         # Clear existing text
#         textbox.clear()
#         time.sleep(0.3)

#         # Insert the message safely
#         driver.execute_script(
#             "arguments[0].textContent = arguments[1];",
#             textbox,
#             message
#         )
#         time.sleep(0.5)

#         # Try clicking send button first
#         try:
#             send_btn = WebDriverWait(driver, 10).until(
#                 EC.element_to_be_clickable((By.XPATH, "//button[@data-testid='compose-btn-send'] | //span[@data-icon='send']"))
#             )
#             send_btn.click()
#         except:
#             # Fallback: press Enter if button not found
#             textbox.send_keys(Keys.END)
#             textbox.send_keys(Keys.RETURN)

#         time.sleep(delay_between_msgs)
#         return True, "sent"
#     except Exception as e:
#         return False, f"send_failed: {e}"



# # -------------------------------
# # Main
# # -------------------------------
# def main():
#     ap = argparse.ArgumentParser(description="Automated WhatsApp messaging via Web (Selenium)")
#     ap.add_argument("--csv", required=True, help="Path to CSV with columns: phone,name,...")
#     ap.add_argument("--template", required=True, help="Path to template.txt with placeholders like {name}")
#     ap.add_argument("--country-code", default="", help="Default country code digits (e.g., 91). Leave blank if numbers already have CC.")
#     ap.add_argument("--profile-dir", default="./wa-profile", help="Chrome profile dir for persistent login")
#     ap.add_argument("--delay", type=float, default=10.0, help="Delay between sends in seconds (>= 8 recommended)")
#     ap.add_argument("--dry-run", action="store_true", help="Print what would be sent without sending")
#     args = ap.parse_args()

#     customers = pd.read_csv(args.csv, dtype=str).fillna("")
#     with open(args.template, "r", encoding="utf-8") as f:
#         template = f.read().strip()

#     driver = build_driver(args.profile_dir)
#     driver.get("https://web.whatsapp.com")
#     print("Open WhatsApp Web…")
#     wait_for_logged_in(driver)
#     print("Logged into WhatsApp Web.")

#     logs = []
#     try:
#         total = len(customers)
#         for i, row in customers.iterrows():
#             raw_number = row.get("phone", "") or row.get("Phone", "")
#             number = sanitize_number(raw_number, args.country_code)
#             message = fill_template(template, row.to_dict())

#             if not number or len(number) < 10:
#                 print(f"[SKIP] Invalid number format: {raw_number}")
#                 logs.append({"phone": raw_number, "status": "invalid_format"})
#                 continue

#             print(f"[{i+1}/{total}] Sending to {number} → {message[:60]}{'...' if len(message)>60 else ''}")

#             if args.dry_run:
#                 logs.append({"phone": number, "status": "dry_run"})
#                 continue

#             ok, reason = send_message(driver, number, message, args.delay)
#             if not ok:
#                 print(f"[RETRY] {number} because '{reason}'")
#                 time.sleep(5)
#                 ok, reason = send_message(driver, number, message, args.delay)

#             logs.append({"phone": number, "status": "sent" if ok else "failed", "reason": reason})
#     finally:
#         pass  # Keep browser open for debugging

#     pd.DataFrame(logs).to_csv("log.csv", index=False)
#     print("Done. See log.csv for per-number results.")
#     print("Tips: If you see many 'chat_not_loaded', increase --delay and ensure stable internet.")


# if __name__ == "__main__":
#     main()




import argparse
import os
import time
import re
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Optional: Auto-install chromedriver if missing
try:
    import chromedriver_autoinstaller
    chromedriver_autoinstaller.install()
except Exception:
    pass


# -------------------------------
# Helpers
# -------------------------------
def sanitize_number(num: str, default_cc: str = "") -> str:
    """Keep only digits; prefix with country code if missing."""
    digits = re.sub(r"\D", "", str(num))
    if not digits:
        return ""
    if default_cc and not digits.startswith(default_cc):
        return default_cc + digits
    return digits


def fill_template(tpl: str, row: dict) -> str:
    try:
        return tpl.format(**row)
    except KeyError:
        return tpl


def build_driver(profile_dir: str = "") -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    if profile_dir:
        options.add_argument(f"--user-data-dir={os.path.abspath(profile_dir)}")
        options.add_argument("--profile-directory=Default")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-extensions")
    options.add_argument("--remote-debugging-port=9222")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])
    return webdriver.Chrome(options=options)


def wait_for_logged_in(driver: webdriver.Chrome, timeout=300):
    WebDriverWait(driver, timeout).until(
        EC.any_of(
            EC.presence_of_element_located((By.XPATH, "//*[@data-testid='chat-list-search']")),
            EC.presence_of_element_located((By.XPATH, "//div[@role='textbox' and @contenteditable='true']"))
        )
    )


def wait_for_chat_ready(driver: webdriver.Chrome, timeout=30):
    """Wait for chat to fully load and return the message textbox."""
    WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located(
            (By.XPATH, "//header//*[@title or @data-testid='conversation-info-header-chat-title']")
        )
    )
    # Find only the real message textbox, not the search bar
    return WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located(
            (By.XPATH, "//footer//div[@role='textbox' and @contenteditable='true']")
        )
    )

def send_message(driver, number, message, delay_between_msgs):
    """Send a message by typing it and clicking Send button or pressing Enter."""
    url = f"https://web.whatsapp.com/send?phone={number}&app_absent=0"
    driver.get(url)

    try:
        textbox = wait_for_chat_ready(driver, timeout=40)
    except:
        return False, "chat_not_loaded"

    try:
        textbox.click()
        time.sleep(0.5)

        # Clear any placeholder text (if exists)
        textbox.clear()

        # Paste message via clipboard for reliability
        driver.execute_script(f"navigator.clipboard.writeText({repr(message)});")
        textbox.send_keys(Keys.CONTROL, "v")
        time.sleep(1)

        # Click Send
        try:
            send_btn = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[@data-testid='compose-btn-send'] | //span[@data-icon='send']")
                )
            )
            send_btn.click()
        except:
            textbox.send_keys(Keys.RETURN)

        time.sleep(delay_between_msgs)
        return True, "sent"
    except Exception as e:
        return False, f"send_failed: {e}"


# -------------------------------
# Main
# -------------------------------
def main():
    ap = argparse.ArgumentParser(description="Automated WhatsApp messaging via Web (Selenium)")
    ap.add_argument("--csv", required=True, help="Path to CSV with columns: phone,name,...")
    ap.add_argument("--template", required=True, help="Path to template.txt with placeholders like {name}")
    ap.add_argument("--country-code", default="", help="Default country code digits (e.g., 91). Leave blank if numbers already have CC.")
    ap.add_argument("--profile-dir", default="./wa-profile", help="Chrome profile dir for persistent login")
    ap.add_argument("--delay", type=float, default=10.0, help="Delay between sends in seconds (>= 8 recommended)")
    ap.add_argument("--dry-run", action="store_true", help="Print what would be sent without sending")
    args = ap.parse_args()

    customers = pd.read_csv(args.csv, dtype=str).fillna("")
    with open(args.template, "r", encoding="utf-8") as f:
        template = f.read().strip()

    driver = build_driver(args.profile_dir)
    driver.get("https://web.whatsapp.com")
    print("Open WhatsApp Web…")
    wait_for_logged_in(driver)
    print("Logged into WhatsApp Web.")

    logs = []
    try:
        total = len(customers)
        for i, row in customers.iterrows():
            raw_number = row.get("phone", "") or row.get("Phone", "")
            number = sanitize_number(raw_number, args.country_code)
            message = fill_template(template, row.to_dict())

            if not number or len(number) < 10:
                print(f"[SKIP] Invalid number format: {raw_number}")
                logs.append({"phone": raw_number, "status": "invalid_format"})
                continue

            print(f"[{i+1}/{total}] Sending to {number} → {message[:60]}{'...' if len(message)>60 else ''}")

            if args.dry_run:
                logs.append({"phone": number, "status": "dry_run"})
                continue

            ok, reason = send_message(driver, number, message, args.delay)
            if not ok:
                print(f"[RETRY] {number} because '{reason}'")
                time.sleep(5)
                ok, reason = send_message(driver, number, message, args.delay)

            logs.append({"phone": number, "status": "sent" if ok else "failed", "reason": reason})
    finally:
        pass  # Keep browser open for debugging

    pd.DataFrame(logs).to_csv("log.csv", index=False)
    print("Done. See log.csv for per-number results.")
    print("Tips: If you see many 'chat_not_loaded', increase --delay and ensure stable internet.")


if __name__ == "__main__":
    main()
