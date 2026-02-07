import argparse
import os
import json
import sys
import subprocess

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

    model = "anthropic/claude-haiku-4.5"
    messages = [{"role": "user", "content": args.p}]
    tools = [{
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
        }, 
        {
            "type":"function",
            "function": {
                "name": "Write",
                "description":"Write content to a file",
                "parameters": {
                    "type":"object",
                    "required":["file_path","content"],
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path of the file to write to"
                        },
                        "content": {
                            "type": "string",
                            "description": "The content to write to the file"
                        }
                    }
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "Bash",
                "description":"Execute a shell command",
                "parameters": {
                    "type": "object",
                    "requires": ["command"],
                    "properties": {
                        "command": {
                            "type":"string",
                            "description": "The command to execute"
                        }
                    }
                }
            }
        }]
    response = None #Used to get the LLM's response

    while True:

        chat = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        response = chat.choices[0].message #gets message response
        messages.append(response.model_dump())


        if response.tool_calls:
            for tool in response.tool_calls:
                if tool.type == "function":
                    args = json.loads(tool.function.arguments)
                    if tool.function.name == "Read":
                        with open(args["file_path"]) as fl:
                            content = fl.read()
                            messages.append({"role":"tool", "tool_call_id":tool.id,"content":content})
                    elif tool.function.name == "Write":
                        with open(args["file_path"],'w+') as fl:
                            content = args["content"]
                            fl.write(content)
                            messages.append({"role":"tool", "tool_call_id":tool.id,"content":content})
                    elif tool.function.name == "Bash":
                        command = args["command"]
                        output = None
                        try:
                            process = subprocess.run(command, shell=True, check=True, capture_output=True)
                            output = process.stdout.decode()

                        except:
                            output = process.stderr.decode()
                        finally:
                            messages.append({"role":"tool", "tool_call_id":tool.id,"content":output})
                        
        else:
            print(response.content, file=sys.stdout)
            break

        # You can use print statements as follows for debugging, they'll be visible when running tests.
        #print("Logs from your program will appear here!", file=sys.stderr)

        # TODO: Uncomment the following line to pass the first stage
        #print(chat.choices[0].message.content)


if __name__ == "__main__":
    main()
