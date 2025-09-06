import streamlit as st 
from pathlib import Path
from langchain.agents import create_sql_agent
from langchain.sql_database import SQLDatabase 
from langchain.callbacks import StreamlitCallbackHandler
# from langchain.agents.agent_toolkits import SQLDatabaseToolkit
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from sqlalchemy import create_engine 
from langchain.agents import initialize_agent, AgentType, create_tool_calling_agent
from langchain.prompts import ChatPromptTemplate
import sqlite3 
from langchain_groq import ChatGroq
import os 
from dotenv import load_dotenv
load_dotenv()

google_api_key = os.getenv('GEMINI_API_KEY')
groq_api_key = os.getenv('GROQ_API_KEY')

st.set_page_config(page_title='LangChain: Chat with SQL DB', page_icon ="🗳️")
st.title("🗳️ LangChain: Chat with SQL DB")

INJECTION_WARNING ="""
                    SQL Agent can be vulnerable to prompt injection. Use a DB role with limited permissins. 
                    Read more [here](https://python.langchain.com/docs/security).
                    """

LOCALDB ="USE_LOCALDB"
MYSQL = "USE_MYSQL"

radio_opt =["Use SQLLite 3 Database- Student.db", "Connect to your SQL Database"]
selected_opt = st.sidebar.radio(label ="Choose the DB which you want to chat", options= radio_opt)

if radio_opt.index(selected_opt)==1:
    db_uri = MYSQL
    mysql_host = st.sidebar.text_input("Provide MySQL Host")
    mysql_user = st.sidebar.text_input("MYSQL User")
    mysql_password = st.sidebar.text_input("MYSQL Password", type="password")
    mysql_db = st.sidebar.text_input("MYSQL database")
else:
    db_uri =LOCALDB


if not db_uri:
    st.info("Please enter the database information and uri")

# llm model 
llm = ChatGroq(groq_api_key= groq_api_key, model_name ="llama-3.3-70b-versatile", streaming = True)
def configure_db(db_uri, mysql_host=None, mysql_user=None, mysql_password=None, mysql_db =None):
    if db_uri== LOCALDB:
        dbfilepath = (Path(__file__).parent/"student.db").absolute()
        print(dbfilepath)
        creator = lambda: sqlite3.connect(f"file:{dbfilepath}?mode=ro", uri= True)
        return SQLDatabase(create_engine("sqlite:///", creator= creator))

    elif db_uri==MYSQL:
        if not (mysql_host and mysql_password and mysql_user and mysql_db):
            st.error("Please provide all MySQL connection details.")
            st.stop()
        return SQLDatabase(create_engine(f"mysql+mysqlconnector://{mysql_user}:{mysql_password}@{mysql_host}/{mysql_db}"))
    
if db_uri==MYSQL:
    db = configure_db(db_uri, mysql_host, mysql_user, mysql_password, mysql_db)
else:
    db = configure_db(db_uri)


# toolkit
toolkit = SQLDatabaseToolkit(db = db, llm =llm)
agent = create_sql_agent(
    llm = llm, 
    toolkit= toolkit,
    verbose = True,
    agent_type = AgentType.ZERO_SHOT_REACT_DESCRIPTION
)

if "messages" not in st.session_state or st.sidebar.button("Clear message history"):
    st.session_state["messages"] =[{"role":"assistant", "content":"How can I help you?"}]

for msg in st.session_state.messages:
    st.chat_message(msg['role']).write(msg['content'])

user_query = st.chat_input(placeholder ="Ask anything from the database")

if user_query:
    st.session_state.messages.append({"role":"user", "content": user_query})
    st.chat_message("user").write(user_query)

    with st.chat_message("assistant"):
        streamlit_callback = StreamlitCallbackHandler(st.container())
        response = agent.invoke(user_query, callbacks=[streamlit_callback])
        st.session_state.messages.append({"role":"assistant", "content": response})
        st.write(response)




