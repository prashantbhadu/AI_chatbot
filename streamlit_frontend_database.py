from langchain_core.messages import AIMessage
import streamlit as st
from langchain_core.messages import HumanMessage
from langgraph_tool_backend import retrieve_all_threads, chatbot
import uuid


# **************** utility functions ************
def generate_thread_id():
    thread_id = uuid.uuid4()
    return thread_id

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state['thread_id'] = thread_id
    add_thread(st.session_state['thread_id'])
    st.session_state['message_history'] = []

def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)

def load_conversation(thread_id):
    state = chatbot.get_state(
        config = {
            'configurable': {
                'thread_id': thread_id
            }
        }
    )
    return state.values.get('messages', [])

if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()  


if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] = retrieve_all_threads()   
if 'thread_titles' not in st.session_state:
    st.session_state['thread_titles'] = {}  



# *****************************Sidebar UI **************
st.sidebar.title('Langgraph Chatbot')
if st.sidebar.button('New Chat'):
    reset_chat()
st.sidebar.header('My Conversations')
for thread_id in st.session_state['chat_threads'][::-1]:
    title = st.session_state['thread_titles'].get(thread_id) or "New Conversation"

    ## limit title length for sidebar
    display_title = title[:35] + "...." if len(title)>35 else title
    if st.sidebar.button(display_title, key=f"thread_{thread_id}"):
        st.session_state['thread_id'] = thread_id
        messages = load_conversation(thread_id)
        temp_msg=[]
        for message in messages:
            if isinstance(message, HumanMessage):
                role='user'
            else:
                role='assistant'    
            temp_msg.append({'role': role, 'content': message.content})    
        st.session_state['message_history'] = temp_msg

## loading the conversation  history    
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])


# ************Chat Input ***********************
user_input  = st.chat_input('Type here')
if user_input:

    # Update the thread title
    thread_id = st.session_state['thread_id']
    if thread_id not in st.session_state['chat_threads']:
        add_thread(thread_id)
    if thread_id not in st.session_state['thread_titles']:
        st.session_state['thread_titles'][thread_id] = user_input


    # first add the message to message_history
    st.session_state['message_history'].append({'role':'user', 'content': user_input})
    with st.chat_message('user'):
        st.text(user_input)
    config= {
        "configurable": {"thread_id": st.session_state["thread_id"]},
        "metadata": {
            "thread_id": st.session_state["thread_id"]
        },
        "run_name": "chat_turn",
    }    
    ## ai message with streaming 
    with st.chat_message('assistant'):
        def ai_only_stream():
            for message_chunk, metadata in chatbot.stream(
                {'messages': [HumanMessage(content=user_input)]},
                config = config,
                stream_mode = 'messages'
            ):
                if isinstance(message_chunk, AIMessage):
                    yield message_chunk.content
        ai_message = st.write_stream(ai_only_stream())

    st.session_state['message_history'].append({'role': 'assistant', 'content': ai_message})
        
