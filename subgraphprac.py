from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import SystemMessage, HumanMessage, BaseMessage
from dotenv import load_dotenv
from langchain_groq import ChatGroq
import os
from langgraph.graph.message import add_messages
load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    groq_api_key=groq_api_key
)
class ParentState(TypedDict):
    question: str
    eng:str
    hindi: str
class SubState(TypedDict):
    msg:str
    translation: str

def translation_node(state:SubState):
    prompt = f" You are a very translator and you will translate the following text in german: {state['msg']}"
    response = llm.invoke(prompt).content
    return {"translation": response}
subgraph = StateGraph(SubState)
subgraph.add_node("translation_node", translation_node)
subgraph.add_edge(START, "translation_node")
subgraph.add_edge("translation_node", END)
subs=subgraph.compile()
def ques_node(state: ParentState):
    prompt = f" you are a very good assitant and you will write a essay on the given topic: {state['question']}"
    response = llm.invoke(prompt).content
    return {"eng":response}

def output_node(state: ParentState):

    response = subs.invoke({"msg":state['eng']})
    return {"hindi": response['translation']}

parentg=StateGraph(ParentState)
parentg.add_node("ques_node", ques_node)
parentg.add_node("output_node", output_node)
parentg.add_edge(START, "ques_node")
parentg.add_edge("ques_node", "output_node")
parentg.add_edge("output_node", END)
output = parentg.compile()
result =output.invoke({"question": "write a essay on the topic of Benefits of Bramcharya"})
print(result)


