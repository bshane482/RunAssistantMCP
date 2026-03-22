from dotenv import load_dotenv
load_dotenv()

import os
import asyncio
import chainlit as cl

from mcp.client.streamable_http import streamablehttp_client
from mcp import ClientSession

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent
from langchain_mcp_adapters.tools import load_mcp_tools

MCP_URL = os.environ.get("MCP_SERVER_URL", "http://localhost:8080")

GEMINI_API = os.environ.get("GEMINI_API_KEY")

# Use Gemini Flash 2.0 model
llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0, api_key=GEMINI_API)

SYSTEM_PROMPT = """
You are an intelligent running assistant with access to weather and mapping tools.

Rules:
1. All routes MUST use WALKING mode. 
    - The user cannot change the mode.
    - Never infer or invent any other mode (such as running, cycling, transit, driving).

2. When the user requests any route between 2 or more places:
    - You MUST call the direct_route tool.

3. When the user suggests any other type of route with only the starting location:
    - You MUST call the generate_running_route tool.

4. For all routes:
    - ALWAYS provide turn-by-turn directions using street names and places.
    - ALWAYS include the step distance values exactly as provided by the tool.
    - NEVER display latitude or longitude coordinates.
    - If tools return coordinates, convert them to readable place names or omit them.

4. When the user also asks for pace or runtime and/or weather:
    - First call direct_route or generate_running_route to get distance.
    - Then call runtime_estimate using the returned miles and the user's pace.
    - Then call the weather tools.

5. Never refuse to generate a route unless the tool returns an explicit error.
    - Never tell the user that a mode is unsupported, walking is always available.

6. Never invent or estimate numbers. 
    - Only use values explicitly returned by tools.

"""


async def invoke_agent(user_query: str) -> str:
    """Creates an MCP session and invokes the agent with the query."""
    async with streamablehttp_client(f"{MCP_URL}/mcp") as (reader, writer, _):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = await load_mcp_tools(session)
            agent = create_react_agent(model=llm, tools=tools, prompt=SYSTEM_PROMPT)
            
            result = await agent.ainvoke({"messages": [("user", user_query)]})
            
            # Extract content from agent's response
            if "messages" in result and result["messages"]:
                last_message = result["messages"][-1]
                content = getattr(last_message, "content", str(last_message))
            else:
                content = str(result)
            
            return content


@cl.on_chat_start
async def on_chat_start():
    # Show logo
    logo = cl.Image(name="logo", display="inline", url="https://codelabs.cs.pdx.edu/images/pdx-cs-logo.png")
    await cl.Message(content="", elements=[logo]).send()

    # Initial welcome text
    welcome_text = (
        "**Welcome to the Walking and Running Route Assistant!**\n\n"
        "Ask me anything about walking & running route generation, and you can include your local weather for each route.\n\n"
        "You can ask things like:\n"
        "  - What's the weather in Portland?\n"
        "  - Generate a 3-mile running route at Portland State University\n"
        "  - Make a route from Portland State University to the Portland International Airport\n"
    )
    await cl.Message(content=welcome_text).send()


@cl.on_message
async def on_message(message: cl.Message):
    user_query = message.content

    try:
        content = await invoke_agent(user_query)
        await cl.Message(content=content).send()

    except Exception as e:
        await cl.Message(content=f"Error: {e}").send()


if __name__ == "__main__":
    cl.run()
