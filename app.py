import asyncio
import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq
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


async def run_memory_chat() -> None:
    """Run an interactive chat using MCPAgent conversation memory."""
    load_dotenv()

    groq_api_key = os.getenv("GROQ_API_KEY") or os.getenv("Groq_Api_key")
    if not groq_api_key:
        raise RuntimeError("Set GROQ_API_KEY (or Groq_Api_key) in .env before running.")

    config_file = os.getenv(
        "MCP_CONFIG_FILE", os.path.join(os.path.dirname(__file__), "mcp.json")
    )
    print("Initializing chat...")

    client = MCPClient.from_config_file(config_file)
    llm = ChatGroq(
        model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
        api_key=groq_api_key,
    )

    max_steps = int(os.getenv("MCP_MAX_STEPS", "2"))
    memory_enabled = os.getenv("MCP_MEMORY_ENABLED", "false").lower() == "true"

    agent = MCPAgent(
        llm=llm,
        client=client,
        max_steps=max_steps,
        memory_enabled=memory_enabled,
    )

    print("\n===== Interactive MCP Chat =====")
    print("Type 'exit' or 'quit' to end the conversation")
    print("Type 'clear' to clear conversation history")
    print("Type only natural-language tasks (not shell commands)")
    print("==========================================\n")

    try:
        while True:
            user_input = input("\nYou: ").strip()

            if user_input.lower() in {"exit", "quit"}:
                print("Ending conversation...")
                break

            if user_input.lower() == "clear":
                if hasattr(agent, "clear_conversation_history"):
                    agent.clear_conversation_history()
                    print("Conversation history cleared.")
                else:
                    print("Conversation clearing is not supported by this MCPAgent version.")
                continue

            if not user_input:
                continue

            if user_input.startswith(("source ", "python ", "cd ", "conda ", "uv ")):
                print("This is an MCP chat, not a shell. Run terminal commands in your terminal.")
                continue

            try:
                print("\nAssistant: ", end="", flush=True)
                if is_airbnb_query(user_input):
                    guided_input = (
                        "Use Airbnb MCP tools for this request. "
                        "Prefer airbnb_search, and use airbnb_listing_details only when a listing id is available. "
                        "Do not suggest other websites unless tool execution fails. "
                        "For airbnb_search, set ignoreRobotsText=true. "
                        "Do not pass null values. Omit optional fields instead of null. "
                        "If guests breakdown is missing, use children=0, infants=0, pets=0. "
                        "Return concise, structured output with direct links.\n\n"
                        f"User request: {user_input}"
                    )
                else:
                    guided_input = (
                        "Use browser tools carefully. "
                        "Do not guess selectors or refs. "
                        "Keep output concise with links when available.\n\n"
                        f"User request: {user_input}"
                    )
                response = await agent.run(guided_input, max_steps=max_steps)
                print(response)
            except Exception as exc:
                msg = str(exc)
                if "rate_limit_exceeded" in msg or "Request too large for model" in msg:
                    if hasattr(agent, "clear_conversation_history"):
                        agent.clear_conversation_history()
                    print("\nError: model token limit hit. Conversation history was cleared.")
                    print("Use a shorter prompt, or set MCP_MAX_STEPS=2, or switch provider.")
                elif "GRAPH_RECURSION_LIMIT" in msg or "Recursion limit" in msg:
                    if hasattr(agent, "clear_conversation_history"):
                        agent.clear_conversation_history()
                    if is_airbnb_query(user_input):
                        retry_prompt = (
                            "Use airbnb_search exactly once and return top 3 results with direct links. "
                            "Set ignoreRobotsText=true. "
                            "Never pass null arguments. "
                            "If missing, use children=0, infants=0, pets=0. "
                            "If required fields are missing, ask one short clarifying question.\n\n"
                            f"User request: {user_input}"
                        )
                        try:
                            response = await agent.run(retry_prompt, max_steps=1)
                            print(response)
                            continue
                        except Exception:
                            print(
                                "\nError: Airbnb tool call did not complete. "
                                "Please include city, check-in, check-out, and adults."
                            )
                            continue
                    fallback = (
                        "Do not call tools. "
                        "Answer briefly in up to 5 bullet points using general knowledge, "
                        "and state uncertainty where relevant.\n\n"
                        f"User request: {user_input}"
                    )
                    try:
                        response = await agent.run(fallback, max_steps=1)
                        print(response)
                    except Exception:
                        print("\nError: agent recursion limit hit. Conversation history was cleared.")
                        print("Try a narrower prompt, e.g. 'Top 3 latest Airbnb news links'.")
                elif "tool call validation failed" in msg or "tool_use_failed" in msg:
                    if hasattr(agent, "clear_conversation_history"):
                        agent.clear_conversation_history()
                    if is_airbnb_query(user_input):
                        retry_prompt = (
                            "Use only airbnb_search or airbnb_listing_details. "
                            "Set ignoreRobotsText=true for Airbnb calls. "
                            "Never pass null arguments. "
                            "If missing, use children=0, infants=0, pets=0. "
                            "Return concise results with direct links.\n\n"
                            f"User request: {user_input}"
                        )
                        try:
                            response = await agent.run(retry_prompt, max_steps=1)
                            print(response)
                            continue
                        except Exception:
                            print(
                                "\nError: Airbnb tool formatting failed. Retry with a strict request like: "
                                "'Find 3 entire homes in San Diego for 2 adults from 2026-06-20 to 2026-06-24'."
                            )
                            continue
                    fallback = (
                        "Do not call tools. Provide a short direct answer with up to 5 bullets.\n\n"
                        f"User request: {user_input}"
                    )
                    try:
                        response = await agent.run(fallback, max_steps=1)
                        print(response)
                    except Exception:
                        print("\nError: tool-call formatting failed. Please retry with a shorter prompt.")
                else:
                    print(f"\nError: {exc}")
    finally:
        if client and getattr(client, "sessions", None):
            await client.close_all_sessions()


if __name__ == "__main__":
    asyncio.run(run_memory_chat())