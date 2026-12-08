from langgraph.types import Checkpointer
from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import SystemMessage, HumanMessage, BaseMessage
from dotenv import load_dotenv
from langchain_groq import ChatGroq
import os
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from langgraph.graph.message import add_messages
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
import requests
import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient  
load_dotenv()
# -------------------
# Tools
# -------------------
_expense_token = os.getenv("FAST_MCP_TOKEN") or os.getenv("FASTMCP_TOKEN")
_expense_headers = {"Authorization": f"Bearer {_expense_token}"} if _expense_token else None
search_tool = DuckDuckGoSearchRun(region="us-en")      
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.7
)
client = MultiServerMCPClient(
    {
       "expense": {
        "transport": "streamable_http",
        "url": "https://weary-peach-turtle.fastmcp.app/mcp",
        "headers": _expense_headers,
        }
    }
)
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


async def build_graph():
    tools = await client.get_tools()

    llm_with_tools = llm.bind_tools(tools)
    #nodes
    async def chat_node(state: ChatState):
        messages = state['messages']
        response = await llm_with_tools.ainvoke(messages)
        return {"messages": [response]}

    tool_node=ToolNode(tools)
    # conn=sqlite3.connect(database='chatbot.db', check_same_thread=False)
    # Checkpointer= SqliteSaver(conn=conn)

    ## Graph Code how to make the connection
    graph = StateGraph(ChatState)
    graph.add_node("chat_node", chat_node)
    graph.add_node("tools", tool_node)

    graph.add_edge(START, 'chat_node')
    graph.add_conditional_edges('chat_node',tools_condition)
    graph.add_edge('tools','chat_node')
    chatbot = graph.compile()
    return chatbot

async def main():
    chatbot = await build_graph()
    result = await chatbot.ainvoke({"messages": [HumanMessage(content="Add the expense of Rs 3000 Asics running shoes ")]})
    print(result['messages'][-1].content)

if __name__ == '__main__':
    asyncio.run(main())






























