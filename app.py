# import time
# import csv
# import json
# import re
# import requests
# from playwright.sync_api import sync_playwright, TimeoutError


# # ============================================================
# # 🔐 STATIC OPENROUTER API KEY
# # ============================================================
# OPENROUTER_API_KEY = ""

# # ============================================================
# # 🌐 OpenRouter Model
# # ============================================================
# OPENROUTER_MODEL = "google/gemma-3-27b-it:free"


# # ------------------------------------------------------------
# # 🧩 Safe Load Wait Helper
# # ------------------------------------------------------------
# def safe_wait_for_load(page, state="load", timeout=15000):
#     try:
#         page.wait_for_load_state(state, timeout=timeout)
#     except TimeoutError:
#         print(f"⚠️ Page did not reach '{state}' — continuing.")


# # ------------------------------------------------------------
# # 🔐 Salesforce Login with FIXED Verification
# # ------------------------------------------------------------
# def perform_login(page, username, password):
#     print("🔐 Attempting login...")

#     page.locator("input[name*='username'], input[type='email']").first.fill(username)
#     page.locator("input[name*='password'], input[type='password']").first.fill(password)
#     page.locator("input[name='Login'], button:has-text('Log In'), button:has-text('Login')").first.click()

#     safe_wait_for_load(page)
#     page.wait_for_timeout(3000)

#     # ---------- MFA Verification Fix ----------
#     if page.locator("input[maxlength='6']").count() > 0 or page.locator("text=Verification Code").count() > 0:
#         print("🔒 Verification detected.")
#         code = input("🔢 Enter verification code: ").strip()

#         page.locator("input[maxlength='6']").first.fill(code)
#         btn = page.locator("button:has-text('Verify'), input[value='Verify']")
#         if btn.count():
#             btn.first.click()
#         else:
#             page.locator("input[maxlength='6']").first.press("Enter")

#         print("⏳ Waiting for Salesforce login redirect...")

#         try:
#             page.wait_for_url("**/lightningc/**", timeout=60000)
#             print("🎉 Lightning detected. Login complete.")
#         except:
#             page.wait_for_load_state("load", timeout=30000)
#             print(f"🎉 Login done. Current URL: {page.url}")
#     else:
#         print("✅ No verification needed.")

#     safe_wait_for_load(page)


# # ------------------------------------------------------------
# # 🔎 Deep Shadow DOM + LWC Extractor (FULL)
# # ------------------------------------------------------------
# def deep_salesforce_dom_extract(page, limit=2000):
#     script = """
#     (() => {
#         function getAllNodes() {
#             const out = [];
            
#             function collect(node, componentTag=null) {
#                 if (!node || node.nodeType !== 1) return;

#                 const tag = node.tagName.toLowerCase();
#                 const attrs = {};
#                 for (let a of node.attributes || []) attrs[a.name] = a.value;

#                 out.push({
#                     tag: tag,
#                     text: (node.innerText || "").trim(),
#                     attrs: attrs,
#                     component: componentTag || tag
#                 });

#                 // 🔥 Extract OPEN shadow root
#                 if (node.shadowRoot) {
#                     collect(node.shadowRoot, tag);
#                 }

#                 // DOM children
#                 for (let child of node.children || []) {
#                     collect(child, componentTag || tag);
#                 }
#             }

#             collect(document.body, null);
#             return out;
#         }

#         return getAllNodes();
#     })();
#     """

#     data = page.evaluate(script)
#     return data[:limit]


# # ------------------------------------------------------------
# # 🧠 AI Classifier for Buttons, Links, Tabs
# # ------------------------------------------------------------
# def ai_classify_ui(dom_data):
#     print(f"🤖 Classifying {len(dom_data)} elements...")

#     prompt = (
#     "You will receive DOM elements extracted from Salesforce (including shadow DOM).\n"
#     "Each element contains: tag, text, attrs.\n\n"
#     "ONLY classify:\n"
#     "1. Buttons: tag='button' OR attrs.role='button' OR attrs.type='button'\n"
#     "2. Links: tag='a'\n"
#     "3. Tabs: elements with role='tab', aria-selected, aria-controls, or class containing 'tab'\n\n"
#     "Return ONLY a JSON array where each item is:\n"
#     "{\n"
#     "  \"tag\": \"<tag>\",\n"
#     "  \"text\": \"<text>\",\n"
#     "  \"attrs\": { ... },\n"
#     "  \"is_event_element\": <true|false>,\n"
#     "  \"events\": [\"click\", ...],\n"
#     "  \"reason\": \"<short reason>\"\n"
#     "}\n\n"
#     "If not a button, link, or tab → is_event_element=false.\n"
#     "Output valid JSON only.\n\n"
#     "Analyze this DOM list:\n"
#     + json.dumps(dom_data, ensure_ascii=False, indent=2)
# )

#     body = {
#         "model": OPENROUTER_MODEL,
#         "messages": [
#             {"role": "system", "content": "Return ONLY valid JSON."},
#             {"role": "user", "content": prompt}
#         ],
#         "temperature": 0.0,
#         "max_tokens": 6000
#     }

#     headers = {
#         "Authorization": f"Bearer {OPENROUTER_API_KEY}",
#         "Content-Type": "application/json"
#     }

#     resp = requests.post("https://openrouter.ai/api/v1/chat/completions", json=body, headers=headers)
#     content = resp.json()["choices"][0]["message"]["content"]

#     try:
#         return json.loads(content)
#     except:
#         m = re.search(r"\[.*\]", content, re.DOTALL)
#         return json.loads(m.group(0)) if m else []


# # ------------------------------------------------------------
# # 🧩 Batch Classifier
# # ------------------------------------------------------------
# def ai_classify_all_batches(dom_data, batch_size=100):
#     all_results = []
#     total = len(dom_data)
#     batches = (total + batch_size - 1) // batch_size

#     for i in range(batches):
#         start = i * batch_size
#         end = min(start + batch_size, total)
#         print(f"📦 Batch {i+1}/{batches} → {start}-{end}")

#         results = ai_classify_ui(dom_data[start:end])

#         # ---- FIX: Ensure index exists ----
#         for offset, r in enumerate(results):
#             r["index"] = start + offset

#         all_results.extend(results)
    
#     return all_results


# # ------------------------------------------------------------
# # 🔍 Extract UI Elements + Save CSV
# # ------------------------------------------------------------
# def extract_ui_elements(page, output_file="salesforce_events.csv", scan_limit=10000):
#     print("🔎 Extracting Salesforce DOM (with shadow DOM)...")

#     # Extract DOM
#     dom_data = deep_salesforce_dom_extract(page, limit=scan_limit)

#     # Add index to DOM items
#     for i, el in enumerate(dom_data):
#         el["index"] = i

#     print(f"📌 Total DOM elements (deep extracted): {len(dom_data)}")

#     # AI classification
#     ai_results = ai_classify_all_batches(dom_data)

#     # Build filtered data safely
#     filtered = []
#     for r in ai_results:
#         if not r.get("is_event_element"):
#             continue

#         idx = r["index"]

#         filtered.append({
#             "tag": r.get("tag", ""),
#             "events": ", ".join(r.get("events", [])),
#             "reason": r.get("reason", "")
#         })

#     # Save CSV
#     with open(output_file, "w", newline="", encoding="utf-8") as f:
#         writer = csv.DictWriter(
#             f, 
#             fieldnames=["tag", "events", "reason"]
#         )
#         writer.writeheader()
#         writer.writerows(filtered)

#     print(f"✅ Saved {len(filtered)} UI elements → {output_file}")


# # ------------------------------------------------------------
# # 🚀 Main Runner
# # ------------------------------------------------------------
# def login_and_scan(url, username, password):
#     with sync_playwright() as p:
#         browser = p.chromium.launch(headless=False, slow_mo=200)
#         page = browser.new_page()
#         page.goto(url)

#         safe_wait_for_load(page)
#         perform_login(page, username, password)

#         page.wait_for_timeout(5000)
#         extract_ui_elements(page)

#         input("Press ENTER to exit...")
#         browser.close()


# # ------------------------------------------------------------
# # 🧩 Run Script
# # ------------------------------------------------------------
# if __name__ == "__main__":
#     target_url = "https://login.salesforce.com/?locale=in"
#     username = input("Username: ").strip()
#     password = input("Password: ").strip()
#     login_and_scan(target_url, username, password)

     
import os
import time
import csv
from playwright.sync_api import sync_playwright, TimeoutError
from google import genai

GOOGLE_API_KEY = ""

# ============================================================
# 🔐 Gemini Client Initialization
# ============================================================
client = genai.Client(api_key=GOOGLE_API_KEY)


# ============================================================
# 🧩 Safe Page Loader
# ============================================================
def safe_wait_for_load(page, state="load", timeout=15000):
    try:
        page.wait_for_load_state(state, timeout=timeout)
    except TimeoutError:
        print(f"⚠️ Page did not reach '{state}' — continuing.")


# ============================================================
# 🔐 Salesforce Login + OTP
# ============================================================
def perform_login(page, username, password):
    print("🔐 Attempting login...")

    page.locator("input[name*='username']").first.fill(username)
    page.locator("input[id='password'], input[name='pw'], input[type='password']").first.fill(password)
    page.locator("input[value='Log In'], button:has-text('Login')").first.click()

    safe_wait_for_load(page)
    page.wait_for_timeout(10000)

    # OTP Check
    if page.locator("input[maxlength='6']").count() > 0:
        print("🔒 MFA Detected! Enter OTP:")
        code = input("🔢 Enter verification code: ")

        page.locator("input[maxlength='6']").fill(code)
        page.locator("button:has-text('Verify'), input[value='Verify']").first.click()

        page.wait_for_timeout(5000)

    safe_wait_for_load(page)
    print("✅ Login Successful!")


# ============================================================
# 🔎 Extract Buttons from DOM + Shadow DOM
# ============================================================
def extract_buttons_from_dom(page):
    script = """
        (() => {
            const out = [];

            function collect(node) {
                if (!node || node.nodeType !== 1) return;

                const tag = node.tagName.toLowerCase();
                const attrs = {};
                for (const a of node.attributes || []) attrs[a.name] = a.value;

                // Identify buttons
                if (
                    tag === "button" ||
                    attrs.role === "button" ||
                    attrs.type === "button" ||
                    tag === "lightning-button" ||
                    tag.includes("button")
                ) {
                    out.push({
                        tag,
                        text: (node.innerText || '').trim(),
                        attrs
                    });
                }

                // Recurse children
                for (const child of node.children || []) collect(child);

                // Open shadow DOM
                if (node.shadowRoot) collect(node.shadowRoot);
            }

            collect(document.body);
            return out;
        })();
    """
    try:
        return page.evaluate(script)
    except:
        return []


# ============================================================
# 🤖 AI Classification (Gemini)
# ============================================================
def classify_button_ai(button):
    prompt = f"""
You are a UI analyzer. Classify the button below:

Button Tag: {button.get('tag')}
Button Text: "{button.get('text')}"
Attributes: {button.get('attrs')}

Return JSON ONLY:
{{
  "purpose": "<short purpose>",
  "category": "<Primary | Secondary | Navigation | Warning | Other>"
}}
    """

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        text = response.text.strip()

        # Extract JSON part
        import json, re
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            return {"purpose": "Unknown", "category": "Other"}

        return json.loads(match.group(0))

    except Exception as e:
        print("❌ AI Error:", e)
        return {"purpose": "Unknown", "category": "Other"}


# ============================================================
# 📸 Screenshot + Extract + AI Classify + Auto Next Page
# ============================================================
def capture_and_scan_pages(page, max_pages=10):
    all_buttons = []

    for p in range(1, max_pages + 1):
        print(f"\n📸 Capturing page {p}...")

        screenshot_file = f"screenshot_page_{p}.png"

        if os.path.exists(screenshot_file):
            os.remove(screenshot_file)

        page.screenshot(path=screenshot_file, full_page=True)
        print(f"✅ Saved screenshot: {screenshot_file}")

        # Extract buttons
        buttons = extract_buttons_from_dom(page)
        print(f"🔍 Found {len(buttons)} buttons")

        # Apply AI classification
        for b in buttons:
            ai = classify_button_ai(b)
            b["purpose"] = ai.get("purpose")
            b["category"] = ai.get("category")

        all_buttons.extend(buttons)

        # Move to next page
        next_btn = page.locator("button:has-text('Next'), a:has-text('Next')")

        if next_btn.count() == 0:
            print("⚠️ No Next button found. Stopping.")
            break

        print("⏭️ Moving to next page...")
        next_btn.first.click()
        page.wait_for_timeout(3000)

    return all_buttons


# ============================================================
# 💾 Save CSV
# ============================================================
def save_buttons_to_csv(buttons, file_name="salesforce_buttons_ai.csv"):
    with open(file_name, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["tag", "text", "attributes", "purpose", "category"]
        )
        writer.writeheader()

        for b in buttons:
            writer.writerow({
                "tag": b.get("tag"),
                "text": b.get("text"),
                "attributes": str(b.get("attrs")),
                "purpose": b.get("purpose"),
                "category": b.get("category")
            })

    print(f"\n💾 Saved {len(buttons)} AI-classified buttons → {file_name}")


# ============================================================
# 🚀 Main Runner
# ============================================================
def login_and_scan(url, username, password):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=200)
        page = browser.new_page()

        page.goto(url)
        safe_wait_for_load(page)

        perform_login(page, username, password)

        print("⏳ Loading Salesforce...")
        page.wait_for_timeout(5000)

        buttons = capture_and_scan_pages(page)

        save_buttons_to_csv(buttons)

        input("\nPress ENTER to exit.")
        browser.close()


# ============================================================
# 🧩 Run Script
# ============================================================
if __name__ == "__main__":
    url = "https://login.salesforce.com/"
    user = input("Username: ").strip()
    pwd = input("Password: ").strip()

    login_and_scan(url, user, pwd)
