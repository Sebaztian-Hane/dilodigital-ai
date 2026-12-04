
import os

from dotenv import load_dotenv
from azure.identity import InteractiveBrowserCredential
from azure.ai.projects import AIProjectClient

load_dotenv()

endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]

agents = {
    "1": os.environ["AGENT_1_NAME"],
    "2": os.environ["AGENT_2_NAME"]
}

with (
    InteractiveBrowserCredential() as credential,
    AIProjectClient(
        endpoint=endpoint,
        credential=credential,
        allow_preview=True
    ) as project_client
):

    print("=== PRUEBA DE MICROSOFT FOUNDRY ===")

    for key, agent_name in agents.items():

        print(f"\nProbando agente: {agent_name}")

        try:
            openai_client = project_client.get_openai_client(
                agent_name=agent_name
            )

            conversation = openai_client.conversations.create()

            response = openai_client.responses.create(
                conversation=conversation.id,
                input=[
                    {
                        "role": "user",
                        "content": "Hola, explica brevemente tus funciones."
                    }
                ]
            )

            print(f"Conversacion: {conversation.id}")
            print(f"Respuesta: {response.output_text}")

        except Exception as error:
            print(f"Error: {error}")
