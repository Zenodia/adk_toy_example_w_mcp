import asyncio
import getpass
import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import InMemoryRunner
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPServerParams
from colorama import Fore
load_dotenv()

if os.environ.get("NVIDIA_API_KEY", "").startswith("nvapi-"):
    print("Valid NVIDIA_API_KEY already in environment. Delete to reset")
else:
    nvapi_key = getpass.getpass("NVAPI Key (starts with nvapi-): ")
    assert nvapi_key.startswith("nvapi-"), f"{nvapi_key[:5]}... is not a valid key"
    os.environ["NVIDIA_API_KEY"] = nvapi_key

N8N_INSTANCE_URL = os.environ.get("N8N_INSTANCE_URL")
N8N_MCP_TOKEN = os.environ.get("N8N_MCP_TOKEN")

base_url = "https://integrate.api.nvidia.com/v1"
root_agent = Agent(
    model=LiteLlm(
        model="openai/nvidia/llama-3.3-nemotron-super-49b-v1.5",
        base_url=base_url,
        api_key=os.environ["NVIDIA_API_KEY"],
    ),
    name="n8n_agent",
    instruction="Help users manage and execute workflows in n8n",
    tools=[
        McpToolset(
            connection_params=StreamableHTTPServerParams(
                url=f"{N8N_INSTANCE_URL}",
                headers={
                    "Authorization": f"Bearer {N8N_MCP_TOKEN}",
                },
            ),
        )
    ],
)


async def main(input_query:str) -> None:
    runner = InMemoryRunner(agent=root_agent)
    await runner.run_debug(
        input_query,
        verbose=True,
    )


if __name__ == "__main__":
    flag = False 
    while not flag :
        print(Fore.WHITE + "Enter ", Fore.RED + 'exit' + Fore.RESET + " to exit the program !")
        input_query = input(Fore.YELLOW + "Enter your query: " + Fore.RESET)
        if "exit" in input_query.lower():
            flag = True
            break
        else:
            asyncio.run(main(input_query))
