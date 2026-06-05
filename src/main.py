from dotenv import load_dotenv
import json

from langgraph.types import Command

from agents import graph
from agents.tools import sql_db_list_tables

load_dotenv()


def main():
    agent = graph.build_agent_graph()
    graph.draw_graph_png(agent)

    question = "Which genre on average has the longest tracks?"
    config = {"configurable": {"thread_id": "sql-agent"}}
    initial_input = {"messages": [{"role": "user", "content": question}]}

    for step in agent.stream(initial_input, config=config, stream_mode="values"):
        if "__interrupt__" in step:
            action = step["__interrupt__"][0]
            print("INTERRUPTED:")
            for request in action.value:
                print(json.dumps(request, indent=2))

            user_choice = input("\nType 'y' to approve, or anything else to exit: ")
            if user_choice.lower() == "y":
                for res in agent.stream(
                    Command(resume={"type": "accept"}),
                    config=config,
                    stream_mode="values",
                ):
                    if "messages" in res:
                        res["messages"][-1].pretty_print()
            else:
                print("Exiting.")
                return
        elif "messages" in step:
            step["messages"][-1].pretty_print()
        else:
            raise ValueError(f"Unsupported stream step type: {type(step)}")


if __name__ == "__main__":
    main()
