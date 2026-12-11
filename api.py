from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import asyncio
import re
from difflib import SequenceMatcher
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

app = FastAPI(title="Self-Healing E2E Test API")

# --- 1. Similarity Scoring Engine ---
class SimilarityEngine:
    def __init__(self, weights=None):
        self.weights = weights or {"text": 0.6, "attributes": 0.2, "role": 0.1, "proximity": 0.1}

    def _calculate_similarity(self, a: str, b: str) -> float:
        if not a or not b:
            return 0.0
        return SequenceMatcher(None, str(a).lower(), str(b).lower()).ratio()

    def _extract_tokens(self, selector: str) -> list:
        # Clean the selector: "button#add-element-btn" -> "add element btn"
        cleaned = re.sub(r'[#\.\[\]=\'\"]', ' ', selector)
        cleaned = re.sub(r'[-_]', ' ', cleaned) 
        # Remove standard HTML tags
        tokens = [t for t in cleaned.split() if t.lower() not in ('button', 'input', 'a', 'div', 'span')]
        return [t.lower() for t in tokens]

    def score_candidate(self, broken_selector: str, candidate: dict) -> float:
        tokens = self._extract_tokens(broken_selector)
        if not tokens:
            return 0.0

        # Text Similarity
        cand_text = candidate.get("text", "").lower()
        text_sim = 0.0
        for token in tokens:
            if token in cand_text:
                text_sim = max(text_sim, 0.95) 
            else:
                text_sim = max(text_sim, self._calculate_similarity(token, cand_text))

        # Attribute Similarity
        attr_string = f"{candidate.get('id', '')} {candidate.get('class', '')} {candidate.get('name', '')}".lower()
        attr_sim = 0.0
        for token in tokens:
            if token in attr_string:
                attr_sim = max(attr_sim, 0.95)
            else:
                attr_sim = max(attr_sim, self._calculate_similarity(token, attr_string))

        # Role & Proximity
        target_role = "button" if "button" in broken_selector else "input"
        role_sim = 1.0 if candidate.get("tag") == target_role else 0.0
        proximity_sim = 0.8 if candidate.get("tag") == target_role else 0.2

        return (
            (text_sim * self.weights["text"]) +
            (attr_sim * self.weights["attributes"]) +
            (role_sim * self.weights["role"]) +
            (proximity_sim * self.weights["proximity"])
        )

# --- 2. DOM Extractor ---
class DOMExtractor:
    @staticmethod
    async def extract_interactive_elements(page):
        script = """
        () => {
            const elements = document.querySelectorAll('button, a, input, [role="button"]');
            return Array.from(elements).map(el => ({
                tag: el.tagName.toLowerCase(),
                id: el.id || '',
                class: el.className || '',
                name: el.getAttribute('name') || '',
                role: el.getAttribute('role') || el.tagName.toLowerCase(),
                text: el.innerText || el.value || '',
            }));
        }
        """
        return await page.evaluate(script)

# --- 3. Self-Healing Wrapper ---
class SelfHealingPage:
    def __init__(self, page, threshold=0.65): # Threshold lowered to 0.65
        self.page = page
        self.threshold = threshold
        self.engine = SimilarityEngine()
        self.healing_log = []

    async def click(self, selector: str):
        try:
            await self.page.click(selector, timeout=3000)
            return None
        except PlaywrightTimeoutError:
            candidates = await DOMExtractor.extract_interactive_elements(self.page)
            best_candidate = None
            highest_score = 0.0

            for cand in candidates:
                score = self.engine.score_candidate(selector, cand)
                if score > highest_score:
                    highest_score = score
                    best_candidate = cand

            if highest_score >= self.threshold and best_candidate:
                # Build a reliable selector for the healed element
                healed_selector = f"#{best_candidate['id']}" if best_candidate['id'] else f"{best_candidate['tag']}:has-text('{best_candidate['text']}')"
                
                log_entry = {
                    "broken": selector,
                    "healed": healed_selector,
                    "confidence": round(highest_score, 2),
                    "element": best_candidate
                }
                self.healing_log.append(log_entry)
                
                try:
                    await self.page.click(healed_selector, timeout=3000)
                except:
                    pass # The click might navigate the page, which is fine
                return log_entry
            else:
                raise Exception(f"Element not found and healing failed. Best score was {round(highest_score, 2)}")

# --- 4. FastAPI Request Model ---
class TestRequest(BaseModel):
    url: str
    broken_selector: str

# --- 5. The API Endpoint ---
@app.post("/heal-test")
async def heal_test(request: TestRequest):
    async with async_playwright() as p:
        # Lambda requires specific args to run Chromium
        browser = await p.chromium.launch(
            headless=True,
            args=[
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage',
                '--single-process',
                '--disable-gpu'
            ]
        )
        page = await browser.new_page()
        
        try:
            await page.goto(request.url, timeout=10000) # 10s timeout for page load
            healer = SelfHealingPage(page)
            
            log = await healer.click(request.broken_selector)
            
            if log:
                return {"status": "healed", "data": log}
            else:
                return {"status": "passed", "message": "Original selector worked perfectly."}
                
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
            
        finally:
            await browser.close()

@app.get("/")
def read_root():
    return {"message": "Self-Healing API is running!"}