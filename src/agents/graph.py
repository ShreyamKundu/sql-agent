import pathlib
from typing import Literal

from langchain.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import InMemorySaver

from . import tools, prompts


def get_model():
    return ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite")


def list_tables(state: MessagesState):
    tool_call = {
        "name": "sql_db_list_tables",
        "args": {},
        "id": "abc123",
        "type": "tool_call",
    }
    tool_call_message = AIMessage(content="", tool_calls=[tool_call])

    list_tables_tool = tools.sql_db_list_tables
    tool_message = list_tables_tool.invoke(tool_call)
    # response = AIMessage(f"Available tables: {tool_message.content}")

    return {"messages": [tool_call_message, tool_message]}


def call_get_schema(state: MessagesState):
    llm_with_tools = get_model().bind_tools([tools.sql_db_schema], tool_choice="any")
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response]}


def generate_query(state: MessagesState):
    system_message = {"role": "system", "content": prompts.generate_query_system_prompt.format(dialect="sqlite", top_k=5)}
    llm_with_tools = get_model().bind_tools([tools.run_query_tool])
    response = llm_with_tools.invoke([system_message] + state["messages"]) 
    return {"messages": [response]}


def check_query(state: MessagesState):
    system_message = {"role": "system", "content": prompts.check_query_system_prompt.format(dialect="sqlite")}
    tool_call = state["messages"][-1].tool_calls[0]
    user_message = {"role": "user", "content": tool_call["args"]["query"]}
    llm_with_tools = get_model().bind_tools([tools.run_query_tool], tool_choice="any")
    response = llm_with_tools.invoke([system_message, user_message])
    response.id = state["messages"][-1].id
    return {"messages": [response]}


def should_continue(state: MessagesState) -> Literal[END, "check_query"]:
    messages = state["messages"]
    last_message = messages[-1]
    if not last_message.tool_calls:
        return END
    else:
        return "check_query"


def build_agent_graph():
    builder = StateGraph(MessagesState)
    builder.add_node(list_tables)
    builder.add_node(call_get_schema)
    builder.add_node(ToolNode([tools.sql_db_schema], name="get_schema"), "get_schema")
    builder.add_node(generate_query)
    builder.add_node(check_query)
    builder.add_node(ToolNode([tools.run_query_tool_with_interrupt], name="run_query"), "run_query")

    builder.add_edge(START, "list_tables")
    builder.add_edge("list_tables", "call_get_schema")
    builder.add_edge("call_get_schema", "get_schema")
    builder.add_edge("get_schema", "generate_query")
    builder.add_conditional_edges("generate_query", should_continue)
    builder.add_edge("check_query", "run_query")
    builder.add_edge("run_query", "generate_query")

    return builder.compile(checkpointer=InMemorySaver())


def draw_graph_png(agent):
    pathlib.Path("graph.png").write_bytes(agent.get_graph().draw_mermaid_png())