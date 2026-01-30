import sys
import os
import argparse
from dotenv import load_dotenv
from google import genai
from google.genai import types
from prompts import system_prompt
from call_function import available_functions, call_function

def main():
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key is None:
        raise RuntimeError("API key not found")
    
    client = genai.Client(api_key=api_key)

    parser = argparse.ArgumentParser(description="Chatbot")
    parser.add_argument("user_prompt", type=str, help="User prompt")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    args = parser.parse_args()

    messages = [types.Content(role="user", parts=[types.Part(text=args.user_prompt)])]

    if args.verbose:
        print(f"User prompt: {args.user_prompt}")

    for _ in range(20):
        ans = generate_content(client, messages, args.verbose)
        if ans == 0:
            return
    print("Maximum number of iterations is reached and the model still hasn't produced a response")
    sys.exit(1)

def generate_content(client, messages, verbose):
    response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=messages,
            config=types.GenerateContentConfig(
                tools=[available_functions],
                system_instruction=system_prompt,
                temperature=0),
            )

    if response is None:
        raise RuntimeError("failed API request")
    
    if verbose:
        print(f"Prompt tokens: {response.usage_metadata.prompt_token_count}")
        print(f"Response tokens: {response.usage_metadata.candidates_token_count}")

    if response.candidates:
        for candidate in response.candidates:
            messages.append(candidate.content)

    if not response.function_calls:
        print("Response:")
        print(response.text)
        return 0
    
    function_call_results = []


    for function_call in response.function_calls:
        function_call_result = call_function(function_call, verbose)
        
        if not function_call_result.parts:
            raise Exception("function call doesn't have parts")
        
        func_response = function_call_result.parts[0].function_response
        if not func_response:
            raise Exception("function call has no response object")
        if not func_response.response:
            raise Exception("function call's response object has no response")
        function_call_results.append(function_call_result.parts[0])
        
        if verbose:
            print(f"-> {func_response.response}")
    
    messages.append(types.Content(role="user", parts=function_call_results))


if __name__ == "__main__":
    main()
