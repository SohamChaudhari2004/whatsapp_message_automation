import argparse
import os
import time
import re
import pandas as pd
from urllib.parse import quote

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
# Configuration
# -------------------------------
IMAGE_PATH = "image.png"  # Set your image file path here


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
        EC.presence_of_element_located((By.XPATH, "//header//*[ @title or @data-testid='conversation-info-header-chat-title' ]"))
    )
    return WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.XPATH, "//div[@role='textbox' and @contenteditable='true']"))
    )


def send_message_with_image(driver, number, message, image_path, delay_between_msgs):
    """Send an image with caption message via WhatsApp Web."""
    url = f"https://web.whatsapp.com/send?phone={number}&text&app_absent=0"
    driver.get(url)

    try:
        textbox = wait_for_chat_ready(driver, timeout=30)
    except:
        return False, "chat_not_loaded"

    try:
        # Click the attachment (clip) button
        attach_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//*[@data-testid='clip']"))
        )
        attach_btn.click()
        time.sleep(1)

        # Upload the image
        file_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, "//input[@accept='image/*,video/mp4,video/3gpp,video/quicktime']"))
        )
        file_input.send_keys(os.path.abspath(image_path))

        # Wait for image preview to load
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, "//div[contains(@class,'_1jJLh') or @data-animate-media-preview]"))
        )

        # Locate caption box dynamically (WhatsApp often changes data-tab)
        caption_box = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (By.XPATH, "//div[@contenteditable='true' and contains(@class,'selectable-text')]")
            )
        )
        caption_box.click()
        caption_box.send_keys(message)
        time.sleep(1)

        # Click send button
        send_btn = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.XPATH, "//*[@data-testid='send']"))
        )
        send_btn.click()

        time.sleep(delay_between_msgs)
        return True, "sent"

    except Exception as e:
        # Fallback: try sending as text if image fails
        try:
            textbox = wait_for_chat_ready(driver, timeout=10)
            textbox.send_keys(message + Keys.ENTER)
            return True, "sent_text_only_due_to_image_error"
        except:
            return False, f"send_failed: {e}"



# -------------------------------
# Main
# -------------------------------
def main():
    ap = argparse.ArgumentParser(description="Automated WhatsApp image+caption sender via Web (Selenium)")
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

            ok, reason = send_message_with_image(driver, number, message, IMAGE_PATH, args.delay)
            if not ok:
                print(f"[RETRY] {number} because '{reason}'")
                time.sleep(5)
                ok, reason = send_message_with_image(driver, number, message, IMAGE_PATH, args.delay)

            logs.append({"phone": number, "status": "sent" if ok else "failed", "reason": reason})
    finally:
        pass  # Keep browser open for debugging

    pd.DataFrame(logs).to_csv("log.csv", index=False)
    print("Done. See log.csv for per-number results.")
    print("Tips: If you see many 'chat_not_loaded', increase --delay and ensure stable internet.")


if __name__ == "__main__":
    main()
