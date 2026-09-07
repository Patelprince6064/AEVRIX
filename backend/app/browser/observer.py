"""Browser page observer — extracts structured information from pages using Playwright."""
from typing import Any, Dict, List, Optional
from backend.app.browser.state import BrowserObservation, BrowserObservationType
from backend.app.core.logging import logger


class BrowserPageObserver:
    """Observes and extracts structured information from browser pages."""

    def __init__(self):
        self._history: Dict[str, List[BrowserObservation]] = {}

    async def observe_page(self, session_id: str, page) -> List[BrowserObservation]:
        observations = []
        try:
            url = page.url
            title = await page.title()
            observations.append(BrowserObservation(
                observation_type=BrowserObservationType.URL_CHANGED.value,
                data={"url": url, "title": title},
            ))
        except Exception as e:
            logger.warning(f"Failed to get URL/title: {e}")

        try:
            text = await self._extract_text(page)
            if text:
                observations.append(BrowserObservation(
                    observation_type=BrowserObservationType.PAGE_TEXT.value,
                    data={"text": text[:5000], "length": len(text)},
                ))
        except Exception as e:
            logger.warning(f"Failed to extract text: {e}")

        try:
            elements = await self._extract_interactive_elements(page)
            if elements:
                observations.append(BrowserObservation(
                    observation_type=BrowserObservationType.PAGE_ELEMENTS.value,
                    data={"elements": elements[:50], "count": len(elements)},
                ))
        except Exception as e:
            logger.warning(f"Failed to extract elements: {e}")

        try:
            has_captcha = await self._detect_captcha(page)
            if has_captcha:
                observations.append(BrowserObservation(
                    observation_type=BrowserObservationType.CAPTCHA_DETECTED.value,
                    data={"detected": True},
                ))
        except Exception:
            pass

        history = self._history.setdefault(session_id, [])
        history.extend(observations)
        return observations

    async def observe_for_changes(self, session_id: str, page,
                                   previous_url: str) -> List[BrowserObservation]:
        observations = []
        try:
            current_url = page.url
            if current_url != previous_url:
                observations.append(BrowserObservation(
                    observation_type=BrowserObservationType.URL_CHANGED.value,
                    data={"previous_url": previous_url, "current_url": current_url},
                ))
            title = await page.title()
            observations.append(BrowserObservation(
                observation_type=BrowserObservationType.PAGE_LOADED.value,
                data={"url": current_url, "title": title},
            ))
        except Exception as e:
            logger.warning(f"Change observation failed: {e}")
        return observations

    async def get_page_summary(self, page) -> str:
        try:
            title = await page.title()
            url = page.url
            text = await self._extract_text(page)
            summary = f"Title: {title}\nURL: {url}"
            if text:
                summary += f"\nContent preview: {text[:500]}"
            return summary
        except Exception as e:
            return f"Failed to get page summary: {e}"

    async def detect_page_state(self, page) -> Dict[str, Any]:
        state = {"url": "", "title": "", "has_forms": False, "has_captcha": False, "is_login_page": False}
        try:
            state["url"] = page.url
            state["title"] = await page.title()
        except Exception:
            pass
        try:
            state["has_forms"] = await page.locator("form").count() > 0
        except Exception:
            pass
        try:
            state["has_captcha"] = await self._detect_captcha(page)
        except Exception:
            pass
        try:
            login_indicators = ["login", "signin", "sign-in", "authenticate"]
            state["is_login_page"] = any(ind in state["title"].lower() for ind in login_indicators)
            if not state["is_login_page"]:
                url_lower = state["url"].lower()
                state["is_login_page"] = any(ind in url_lower for ind in login_indicators)
        except Exception:
            pass
        return state

    def get_observation_history(self, session_id: str) -> List[Dict]:
        return [o.to_dict() for o in self._history.get(session_id, [])]

    def clear_history(self, session_id: str) -> None:
        self._history.pop(session_id, None)

    async def _extract_text(self, page) -> str:
        try:
            return await page.inner_text("body")
        except Exception:
            try:
                return await page.evaluate("() => document.body?.innerText || ''")
            except Exception:
                return ""

    async def _extract_interactive_elements(self, page) -> List[Dict[str, Any]]:
        elements = []
        selectors = [
            ("button", "button"),
            ("a", "a[href]"),
            ("input", "input:not([type='hidden'])"),
            ("select", "select"),
            ("textarea", "textarea"),
        ]
        for elem_type, selector in selectors:
            try:
                locators = page.locator(selector)
                count = await locators.count()
                for i in range(min(count, 20)):
                    try:
                        locator = locators.nth(i)
                        text = (await locator.inner_text())[:100] if elem_type in ("button", "a") else ""
                        attrs = await locator.evaluate(
                            """el => ({
                                tag: el.tagName,
                                type: el.type || '',
                                name: el.name || '',
                                id: el.id || '',
                                href: el.href || '',
                                placeholder: el.placeholder || '',
                                ariaLabel: el.getAttribute('aria-label') || '',
                                role: el.getAttribute('role') || '',
                                visible: el.offsetParent !== null,
                            })""")
                        elements.append({
                            "type": elem_type,
                            "text": text.strip(),
                            "attributes": attrs,
                        })
                    except Exception:
                        continue
            except Exception:
                continue
        return elements

    async def _detect_captcha(self, page) -> bool:
        indicators = ["captcha", "recaptcha", "verify you are human", "prove you are not a robot"]
        try:
            text = await page.inner_text("body")
            text_lower = text.lower()[:2000]
            return any(ind in text_lower for ind in indicators)
        except Exception:
            return False
