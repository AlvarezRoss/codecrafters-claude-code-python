import argparse
import os
import json
import sys

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": args.p}],
        tools=[{
            "type": "function", #for tools we use the function type
            "function" : {
                "name": "Read",
                "description": "Read and return the contents of a file",
                "parameters": { #JSON Schema
                    "type": "object",
                    "properties": { #definition of parameters in this case a path
                        "file_path" : {
                            "type": "string",
                            "description": "the path to the file to read"
                        }
                    }
                },
                "required": ["file_path"] #mandatory parameters
            }
        }]
    )

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    # TODO: Uncomment the following line to pass the first stage
    #print(chat.choices[0].message.content)

    try:
        tool = chat.choices[0].message.tool_calls[0] #gets the first element in the tool calls array
        if tool.type == "function" and tool.function.name == "Read":
            arguments = json.loads(tool.function.arguments) #gets parameters from respose array
            with open(arguments["file_path"]) as fl: #gets contents of the file_path argument
                print(fl.read())

    except:
        print(chat.choices[0].message.content)    


if __name__ == "__main__":
    main()
