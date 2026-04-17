import json
import os
import re
from typing import Optional

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from mcp_use import MCPAgent, MCPClient


def is_airbnb_query(text: str) -> bool:
    q = text.lower()
    keywords = (
        "airbnb",
        "listing",
        "listings",
        "checkin",
        "checkout",
        "entire home",
        "private room",
        "shared room",
        "hotel room",
        "adults",
        "children",
        "infants",
        "pets",
    )
    return any(k in q for k in keywords)


class MCPChatService:
    def __init__(self, config_file: str) -> None:
        self.config_file = config_file
        self.client: Optional[MCPClient] = None
        self.agent: Optional[MCPAgent] = None
        self.max_steps = int(os.getenv("MCP_MAX_STEPS", "2"))
        self.memory_enabled = os.getenv("MCP_MEMORY_ENABLED", "false").lower() == "true"

    def _build_llm(self):
        openai_api_key = os.getenv("OPENAI_API_KEY")
        groq_api_key = os.getenv("GROQ_API_KEY") or os.getenv("Groq_Api_key")

        if openai_api_key:
            model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
            return ChatOpenAI(model=model, api_key=openai_api_key)

        if groq_api_key:
            model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
            return ChatGroq(model=model, api_key=groq_api_key)

        raise RuntimeError("Set OPENAI_API_KEY or GROQ_API_KEY in .env before running.")

    async def start(self) -> None:
        load_dotenv()
        self.client = MCPClient.from_config_file(self.config_file)
        self.agent = MCPAgent(
            llm=self._build_llm(),
            client=self.client,
            max_steps=self.max_steps,
            memory_enabled=self.memory_enabled,
        )

    async def _direct_airbnb_search(self, cleaned: str) -> str | None:
        if not self.client:
            return None

        location_match = re.search(
            r"\bin\s+([A-Za-z][A-Za-z\s\-'.]+?)\s+for\s+\d+\s+adults?",
            cleaned,
            re.IGNORECASE,
        )
        dates = re.findall(r"\b20\d{2}-\d{2}-\d{2}\b", cleaned)
        adults_match = re.search(r"(\d+)\s+adults?", cleaned, re.IGNORECASE)

        if not location_match or len(dates) < 2 or not adults_match:
            return None

        location = location_match.group(1).strip(" .,")
        checkin, checkout = dates[0], dates[1]
        adults = int(adults_match.group(1))

        params: dict[str, object] = {
            "location": location,
            "checkin": checkin,
            "checkout": checkout,
            "adults": adults,
            "children": 0,
            "infants": 0,
            "pets": 0,
            "ignoreRobotsText": True,
        }

        if "entire home" in cleaned.lower():
            params["propertyType"] = "entire_home"

        max_price_match = re.search(r"(?:max|under|below)\s*\$?(\d+)", cleaned, re.IGNORECASE)
        if max_price_match:
            params["maxPrice"] = int(max_price_match.group(1))

        count_match = re.search(r"\b(\d{1,2})\b", cleaned)
        count = int(count_match.group(1)) if count_match else 5
        count = max(1, min(count, 10))

        if "airbnb" not in self.client.sessions:
            await self.client.create_session("airbnb")

        session = self.client.get_session("airbnb")
        result = await session.call_tool("airbnb_search", params)
        payload_text = result.content[0].text if result.content else "{}"
        payload = json.loads(payload_text)

        if payload.get("error"):
            return (
                f"Airbnb search error: {payload.get('error')}\n"
                f"URL: {payload.get('url', 'N/A')}"
            )

        items = payload.get("searchResults", [])[:count]
        if not items:
            return "No Airbnb listings found for that query."

        lines = []
        for idx, item in enumerate(items, 1):
            name = (
                item.get("demandStayListing", {})
                .get("description", {})
                .get("name", {})
                .get("localizedStringWithTranslationPreference")
                or item.get("name")
                or "Airbnb listing"
            )
            url = item.get("url", "")
            lines.append(f"{idx}. {name}")
            if url:
                lines.append(f"   Link: {url}")
        return "\n".join(lines)

    async def chat(self, user_input: str) -> str:
        if not self.agent:
            raise RuntimeError("Service not initialized")

        cleaned = user_input.strip()
        is_airbnb = is_airbnb_query(cleaned)
        if not cleaned:
            return "Please enter a message."

        if cleaned.startswith(("source ", "python ", "cd ", "conda ", "uv ")):
            return "This is chat input, not a shell. Run terminal commands in your terminal."

        if is_airbnb:
            direct = await self._direct_airbnb_search(cleaned)
            if direct is not None:
                return direct

        if is_airbnb:
            guided_input = (
                "Use Airbnb MCP tools for this request. "
                "Prefer airbnb_search, and use airbnb_listing_details only when a listing id is available. "
                "Do not suggest other websites unless tool execution fails. "
                "For airbnb_search, set ignoreRobotsText=true. "
                "Do not pass null values. Omit optional fields instead of null. "
                "If guests breakdown is missing, use children=0, infants=0, pets=0. "
                "Return concise, structured output with direct links.\n\n"
                f"User request: {cleaned}"
            )
        else:
            guided_input = (
                "Use browser tools carefully. "
                "Do not guess selectors or refs. "
                "Keep output concise with links when available.\n\n"
                f"User request: {cleaned}"
            )

        try:
            response = await self.agent.run(guided_input, max_steps=self.max_steps)
            return str(response)
        except Exception as exc:  # noqa: BLE001
            msg = str(exc)
            if "rate_limit_exceeded" in msg or "Request too large for model" in msg:
                if hasattr(self.agent, "clear_conversation_history"):
                    self.agent.clear_conversation_history()
                return (
                    "Model token limit hit. I cleared conversation history. "
                    "Try a shorter prompt or lower MCP_MAX_STEPS to 2."
                )
            if "GRAPH_RECURSION_LIMIT" in msg or "Recursion limit" in msg:
                if hasattr(self.agent, "clear_conversation_history"):
                    self.agent.clear_conversation_history()
                if is_airbnb:
                    retry_prompt = (
                        "Use airbnb_search exactly once and return top 3 results with direct links. "
                        "Set ignoreRobotsText=true. "
                        "Never pass null arguments. "
                        "If missing, use children=0, infants=0, pets=0. "
                        "If required fields are missing, ask one short clarifying question.\n\n"
                        f"User request: {cleaned}"
                    )
                    try:
                        response = await self.agent.run(retry_prompt, max_steps=1)
                        return str(response)
                    except Exception:
                        return (
                            "Airbnb tool call did not complete. Please ask with city, check-in, check-out, "
                            "and adults (example: 'Find 5 entire homes in San Diego for 2 adults from "
                            "2026-06-20 to 2026-06-24')."
                        )
                fallback = (
                    "Do not call tools. "
                    "Answer briefly in up to 5 bullet points using general knowledge, "
                    "and state uncertainty where relevant.\n\n"
                    f"User request: {cleaned}"
                )
                try:
                    response = await self.agent.run(fallback, max_steps=1)
                    return str(response)
                except Exception:
                    return "Agent recursion limit hit. Try a narrower prompt."
            if "tool call validation failed" in msg or "tool_use_failed" in msg:
                if hasattr(self.agent, "clear_conversation_history"):
                    self.agent.clear_conversation_history()
                if is_airbnb:
                    retry_prompt = (
                        "Use only airbnb_search or airbnb_listing_details. "
                        "Set ignoreRobotsText=true for Airbnb calls. "
                        "Never pass null arguments. "
                        "If missing, use children=0, infants=0, pets=0. "
                        "Return concise results with direct links.\n\n"
                        f"User request: {cleaned}"
                    )
                    try:
                        response = await self.agent.run(retry_prompt, max_steps=1)
                        return str(response)
                    except Exception:
                        return (
                            "Airbnb tool formatting failed in this run. Please retry with a strict request, e.g. "
                            "'Find 3 private rooms in Austin for 1 adult from 2026-07-10 to 2026-07-13 with max price 120'."
                        )
                fallback = (
                    "Do not call tools. "
                    "Provide a short direct answer with up to 5 bullets.\n\n"
                    f"User request: {cleaned}"
                )
                try:
                    response = await self.agent.run(fallback, max_steps=1)
                    return str(response)
                except Exception:
                    return "Tool-call formatting failed. Please retry with a shorter prompt."
            return f"Error: {exc}"

    async def clear(self) -> str:
        if self.agent and hasattr(self.agent, "clear_conversation_history"):
            self.agent.clear_conversation_history()
            return "Conversation history cleared."
        return "Conversation clearing is not supported by this MCPAgent version."

    async def close(self) -> None:
        if self.client and getattr(self.client, "sessions", None):
            await self.client.close_all_sessions()
