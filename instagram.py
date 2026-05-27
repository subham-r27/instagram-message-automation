from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import pandas as pd
import random
import csv


def to_bmp_safe_text(text):
    """Remove non-BMP chars (e.g., some emojis) unsupported by ChromeDriver send_keys."""
    return "".join(ch for ch in text if ord(ch) <= 0xFFFF)

# CSV File Reading with specified encoding and removing leading/trailing whitespaces
data = pd.read_csv("profile_links.csv", header=None, names=['Profile Links'], encoding='latin1', skipinitialspace=True, skip_blank_lines=True)

profile_links = data['Profile Links'].str.strip().tolist()


# Configuring the Chrome driver and Handling Notification Alert
options = webdriver.ChromeOptions()
prefs = {"profile.default_content_setting_values.notifications": 2}
options.add_experimental_option("prefs", prefs)
driver = webdriver.Chrome(options=options)

# Opening the Instagram Website
driver.get("https://www.instagram.com/accounts/login/")
WebDriverWait(driver, 20).until(
    lambda d: d.execute_script("return document.readyState") == "complete"
)

print("Please log in manually in the opened browser.")
input("After login completes and Instagram home page is visible, press Enter to continue...")

# Basic check to ensure login page is not still active
if "accounts/login" in driver.current_url:
    raise RuntimeError("Login was not completed. Please run again and finish manual login first.")

number = 1

# The script will randomly send any message from the array to each user profile
messages = [
    """Hi ✨ We’re Aural Essence — a D2C wellness brand crafting pure, steam-distilled botanical hydrosols inspired by nature and mindful self-care. We’ve been genuinely loving your content, and we feel your aesthetic and vibe align beautifully with our brand 🌿 We’d love to explore a barter collaboration with you! If you’re open to it, we’d be happy to send you a curated set of our hydrosols in exchange for a reel/story/review created in your own authentic style.
You can explore us here:
Instagram: "@auralessenceindia" (https://www.instagram.com/auralessenceindia?igsh=eTNsNnlyamwwZzVn)
Website: "Aural Essence Official Website" (https://www.auralessence.in)
Let us know if this interests you — we’d love to connect ✨""",
    # Add more messages as needed
]

# --- pacing (faster = higher spam / automation detection risk) ---
# None = process every row in the CSV. Set an int (e.g. 10) to cap sends per run ("stress test").
MAX_MESSAGES_PER_RUN = None
# "instant" = paste whole message | "word" = type word-by-word (moderate) | "char" = slowest
TYPING_MODE = "word"
TYPING_DELAY_PER_CHAR = (0.1, 0.1)   # used when TYPING_MODE == "char"
TYPING_DELAY_PER_WORD = (0.1, 0.2)   # used when TYPING_MODE == "word"
# Random pause after each successful send, in seconds.
DELAY_AFTER_SEND_SEC = (3.5, 5.0)
# Long cooldown: 0 = disabled. If N > 0, after every N successful sends, wait LONG_COOLDOWN_SEC.
LONG_COOLDOWN_AFTER_EVERY_N_SENDS = 0
LONG_COOLDOWN_SEC = (120, 300)  # 2–5 minutes when enabled

messages_sent = 0

# Create a new CSV file for updated status
updated_file_path = "profile_links_updated.csv"

with open(updated_file_path, 'w', newline='', encoding='latin1') as updated_csv:
    writer = csv.writer(updated_csv)
    writer.writerow(['Profile Links', 'Status'])  # Writing header

    for profile_link in profile_links:
        try:
            if MAX_MESSAGES_PER_RUN is not None and messages_sent >= MAX_MESSAGES_PER_RUN:
                print("Message cap reached (MAX_MESSAGES_PER_RUN). Exiting...")
                break

            driver.get(profile_link)
            WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.TAG_NAME, "body")))

            # Prefer resilient selectors over absolute XPaths
            message_button_selectors = [
                (By.XPATH, "//header//div[@role='button' and normalize-space()='Message']"),
                (By.XPATH, "//header//a[contains(@href,'/direct/t/')]"),
                (By.XPATH, "//a[contains(@href,'/direct/new/')]"),
            ]

            message_button = None
            for by, selector in message_button_selectors:
                try:
                    message_button = WebDriverWait(driver, 8).until(
                        EC.element_to_be_clickable((by, selector))
                    )
                    break
                except Exception:
                    continue

            if message_button is None:
                raise RuntimeError("Could not find a clickable Message button on profile page.")

            message_button.click()

            message_input_selectors = [
                (By.XPATH, "//div[@role='textbox']"),
                (By.XPATH, "//textarea[@placeholder='Message...']"),
                (By.XPATH, "//p[contains(@class,'xat24cr')]"),
            ]

            msg = None
            for by, selector in message_input_selectors:
                try:
                    msg = WebDriverWait(driver, 12).until(
                        EC.presence_of_element_located((by, selector))
                    )
                    break
                except Exception:
                    continue

            if msg is None:
                raise RuntimeError("Could not find message input box.")

            # Randomly selecting a message from the array to send to each user
            selected_message = random.choice(messages)
            selected_message = to_bmp_safe_text(selected_message)

            if not selected_message.strip():
                raise RuntimeError("Selected message became empty after removing unsupported characters.")

            if TYPING_MODE == "char":
                for letters in selected_message:
                    msg.send_keys(letters)
                    time.sleep(random.uniform(*TYPING_DELAY_PER_CHAR))
            elif TYPING_MODE == "word":
                words = selected_message.split()
                for i, word in enumerate(words):
                    if i > 0:
                        msg.send_keys(" ")
                    msg.send_keys(word)
                    time.sleep(random.uniform(*TYPING_DELAY_PER_WORD))
            else:
                msg.send_keys(selected_message)

            msg.send_keys(Keys.ENTER)
            print("Message sent to\t", profile_link)

            messages_sent += 1

            # Update the status in the new CSV file
            writer.writerow([profile_link, "Completed"])
            print(f"Profile link {profile_link} marked as 'Completed' in the original file")

            time.sleep(random.uniform(*DELAY_AFTER_SEND_SEC))

            if (
                LONG_COOLDOWN_AFTER_EVERY_N_SENDS > 0
                and messages_sent % LONG_COOLDOWN_AFTER_EVERY_N_SENDS == 0
            ):
                total_delay = random.uniform(*LONG_COOLDOWN_SEC)
                print(f"Long cooldown: waiting {total_delay / 60:.1f} minutes...")
                time.sleep(total_delay)

        except Exception as e:
            print("Error sending message to", profile_link, ":", e)

            # Update the status in the new CSV file
            writer.writerow([profile_link, "Failed"])
            print(f"Profile link {profile_link} marked as 'Failed' in the original file")

        print(number, "-----------------------------------------Moving to the next Profile---------------------------------------------")
        number += 1

driver.quit()