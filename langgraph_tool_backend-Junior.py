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
load_dotenv()
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
import requests


# -------------------
# Tools
# ------------------
search_tool = DuckDuckGoSearchRun(region="us-en")

@tool
def calculator(first_num:float, second_num:float, operation:str) ->dict:
    """ This tool is used to calculate the numerical values use it when 
    user ask to calculate something"""
    if operation=='add':
        return {"answer": first_num + second_num}
    elif operation=='sub':
        return {"answer": first_num - second_num}
    elif operation=='mul':
        return {"answer": first_num * second_num}
    elif operation=='div':
        if second_num ==0:
            return {"answer": "Cannot divide by zero"}
        return {"answer": first_num / second_num}
    elif operation in ('mod', 'modulus', '%'):
        if second_num == 0:
            return {"answer": "Cannot calculate modulus with zero"}
        return {"answer": first_num % second_num}
    else:
        return {"answer": "Operation not supported"}
                
llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.7
)

tools = [search_tool, calculator]
llm_with_tools = llm.bind_tools(tools)

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    

def chat_node(state: ChatState):
    messages = state['messages']
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

tool_node=ToolNode(tools)
conn=sqlite3.connect(database='chatbot.db', check_same_thread=False)
Checkpointer= SqliteSaver(conn=conn)

## Graph Code how to make the connection
graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)

graph.add_edge(START, 'chat_node')
graph.add_conditional_edges('chat_node',tools_condition)
graph.add_edge('tools','chat_node')
chatbot = graph.compile(checkpointer= Checkpointer)

# helper function
def retrieve_all_threads():
    all_threads = set()
    for checkpoint in Checkpointer.list(None):
        all_threads.add(checkpoint.config['configurable']['thread_id'])

    return list(all_threads)    
