import time
import csv
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

URL = "https://www.dell.com/support/product-details/en-in/product/latitude-13-7350-2-in-1-laptop/drivers"
OUTPUT_CSV = "dell_drivers_headless_clean.csv"

# ---------------- Chrome Options ----------------
options = webdriver.ChromeOptions()
options.add_argument("--headless=new")
options.add_argument("--window-size=1920,1080")
options.add_argument("--disable-gpu")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--no-sandbox")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_argument("--log-level=3")
options.add_argument(
    "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)

try:
    driver.get(URL)
    driver.set_window_size(1920, 1080)

    WebDriverWait(driver, 30).until(
        EC.presence_of_element_located((By.TAG_NAME, "body"))
    )

    # Accept cookies if present
    try:
        cookie_btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.ID, "onetrust-accept-btn-handler"))
        )
        driver.execute_script("arguments[0].click();", cookie_btn)
        print("Accepted cookies")
    except:
        print("No cookie banner found")

    # Click "Select Drivers"
    select_btn = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.ID, "dnd-manual-drivers"))
    )
    driver.execute_script("arguments[0].click();", select_btn)
    time.sleep(3)

    # Expand all rows
    expand_buttons = WebDriverWait(driver, 30).until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "button.dds__td--expandable__button")
        )
    )
    for btn in expand_buttons:
        driver.execute_script(
            "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
            btn,
        )
        time.sleep(0.3)
        try:
            driver.execute_script("arguments[0].click();", btn)
        except:
            continue
        time.sleep(0.3)

    # Extract data
    soup = BeautifulSoup(driver.page_source, "html.parser")
    data = []

    for row in soup.select("div.dds__tr--expanded"):
        file_name = ""
        version = ""
        divs = row.select(
            "div.dds__col-1.dds__col--sm-3.dds__col--md-6.dds__mb-3"
        )
        for div in divs:
            heading = div.select_one("h6")
            if not heading:
                continue
            heading_text = heading.get_text(strip=True)
            value_text = div.get_text(strip=True).replace(heading_text, "")

            if heading_text == "File Name":
                match = re.search(r"[\w\-_.]+(?:\.exe|\.zip|\.cab)", value_text, re.IGNORECASE)
                if match:
                    file_name = match.group(0)

            elif heading_text == "Version":
                version = value_text.split("|")[0].strip()

        if file_name and version:
            data.append([file_name, version])

    # ---------- Filter files that contain keywords AND valid extensions ----------
     # Whole-word patterns
    intel_re = re.compile(r"\bIntel\b", re.IGNORECASE)
    others_re = re.compile(r"\b(Driver|Wi-Fi|audio|graphics|bluetooth)\b", re.IGNORECASE)

    filtered_results = []
    for fname, ver in data:
    # Only keep rows that have Intel AND at least one of the other keywords
        if intel_re.search(fname) and others_re.search(fname):
            filtered_results.append([fname, ver])


    # Save CSV
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["File Name", "Version"])
        writer.writerows(filtered_results)

    print(f"✅ Data saved to {OUTPUT_CSV} ({len(filtered_results)} rows)")

finally:
    driver.quit()
    print("Finished.")
