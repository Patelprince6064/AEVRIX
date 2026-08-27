"""Page observation system for computer-use sessions."""
from typing import Any, Dict, List, Optional
from backend.app.computer_use.state import Observation, ObservationType
from backend.app.core.logging import logger


class PageObserver:
    """Observes and extracts structured information from web pages."""

    def __init__(self):
        self._observation_history: Dict[str, List[Observation]] = {}

    def observe_page(self, session_id: str, page_data: Dict[str, Any]) -> List[Observation]:
        observations = []
        if "url" in page_data:
            obs = Observation(
                observation_type=ObservationType.URL.value,
                data={"url": page_data["url"], "title": page_data.get("title", "")},
                reference=page_data["url"],
            )
            observations.append(obs)
        if "dom" in page_data or "html" in page_data:
            dom_content = page_data.get("dom", page_data.get("html", ""))
            elements = self._extract_ui_elements(dom_content)
            obs = Observation(
                observation_type=ObservationType.DOM.value,
                data={"elements": elements, "element_count": len(elements)},
                reference=f"dom_{session_id}",
            )
            observations.append(obs)
        if "accessibility_tree" in page_data:
            obs = Observation(
                observation_type=ObservationType.ACCESSIBILITY_TREE.value,
                data={"tree": page_data["accessibility_tree"]},
                reference=f"a11y_{session_id}",
            )
            observations.append(obs)
        if "text" in page_data:
            obs = Observation(
                observation_type=ObservationType.PAGE_TEXT.value,
                data={"text": page_data["text"][:5000]},
                reference=f"text_{session_id}",
            )
            observations.append(obs)
        if "screenshot" in page_data:
            obs = Observation(
                observation_type=ObservationType.SCREENSHOT.value,
                data={"screenshot_id": page_data["screenshot"]},
                reference=f"screenshot_{session_id}",
            )
            observations.append(obs)
        history = self._observation_history.setdefault(session_id, [])
        history.extend(observations)
        return observations

    def get_last_observation(self, session_id: str) -> Optional[Observation]:
        history = self._observation_history.get(session_id, [])
        return history[-1] if history else None

    def get_observation_history(self, session_id: str) -> List[Dict]:
        return [o.to_dict() for o in self._observation_history.get(session_id, [])]

    def detect_changes(self, session_id: str, current_url: str) -> Dict[str, Any]:
        history = self._observation_history.get(session_id, [])
        prev_url_obs = None
        for obs in reversed(history):
            if obs.observation_type == ObservationType.URL.value:
                prev_url_obs = obs
                break
        changed = False
        if prev_url_obs:
            prev_url = prev_url_obs.data.get("url", "")
            changed = prev_url != current_url
        return {"changed": changed, "previous_url": prev_url_obs.data.get("url") if prev_url_obs else None, "current_url": current_url}

    def clear_history(self, session_id: str) -> None:
        self._observation_history.pop(session_id, None)

    def _extract_ui_elements(self, html_content: str) -> List[Dict[str, Any]]:
        elements = []
        if not html_content:
            return elements
        import re
        button_pattern = re.compile(r'<button[^>]*>(.*?)</button>', re.DOTALL | re.IGNORECASE)
        for match in button_pattern.finditer(html_content):
            text = re.sub(r'<[^>]+>', '', match.group(1)).strip()
            if text:
                elements.append({"type": "button", "text": text})
        link_pattern = re.compile(r'<a[^>]*href=["\']([^"\']*)["\'][^>]*>(.*?)</a>', re.DOTALL | re.IGNORECASE)
        for match in link_pattern.finditer(html_content):
            href = match.group(1)
            text = re.sub(r'<[^>]+>', '', match.group(2)).strip()
            if text:
                elements.append({"type": "link", "text": text, "href": href})
        input_pattern = re.compile(r'<input[^>]*>', re.IGNORECASE)
        for match in input_pattern.finditer(html_content):
            tag = match.group(0)
            input_type = "text"
            type_match = re.search(r'type=["\']([^"\']*)["\']', tag)
            if type_match:
                input_type = type_match.group(1)
            name_match = re.search(r'name=["\']([^"\']*)["\']', tag)
            name = name_match.group(1) if name_match else ""
            elements.append({"type": "input", "input_type": input_type, "name": name})
        select_pattern = re.compile(r'<select[^>]*>(.*?)</select>', re.DOTALL | re.IGNORECASE)
        for match in select_pattern.finditer(html_content):
            name_match = re.search(r'name=["\']([^"\']*)["\']', match.group(0))
            name = name_match.group(1) if name_match else ""
            elements.append({"type": "select", "name": name})
        textarea_pattern = re.compile(r'<textarea[^>]*>(.*?)</textarea>', re.DOTALL | re.IGNORECASE)
        for match in textarea_pattern.finditer(html_content):
            name_match = re.search(r'name=["\']([^"\']*)["\']', match.group(0))
            name = name_match.group(1) if name_match else ""
            elements.append({"type": "textarea", "name": name})
        return elements
