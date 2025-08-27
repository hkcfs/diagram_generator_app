import ollama
import json
import os
from app.diagram_configs import OLLAMA_MODEL, get_diagram_type_prompt, get_diagram_generation_prompt, SUPPORTED_DIAGRAM_TYPES

def get_ollama_client():
    """Initializes and returns an Ollama client, respecting OLLAMA_HOST env var."""
    ollama_host = os.getenv('OLLAMA_HOST')
    if ollama_host:
        print(f"Attempting to connect to Ollama at: {ollama_host}")
        return ollama.Client(host=ollama_host)
    else:
        print("OLLAMA_HOST environment variable not set. Using default Ollama client (usually http://localhost:11434).")
        return ollama.Client()


def identify_diagram_type(text_content):
    """Identifies the diagram type using Ollama."""
    try:
        client = get_ollama_client()
        prompt = get_diagram_type_prompt(text_content, SUPPORTED_DIAGRAM_TYPES)
        response = client.chat(
            model=OLLAMA_MODEL,
            messages=[{'role': 'user', 'content': prompt}],
            options={'temperature': 0.1} # Low temperature for specific choice
        )
        identified_type = response['message']['content'].strip()
        
        # Validate if the identified type is in our supported list
        if identified_type in SUPPORTED_DIAGRAM_TYPES:
            return identified_type
        else:
            print(f"Ollama suggested an unsupported type: '{identified_type}'. Falling back to 'Generic Process'.")
            return "Generic Process" # Fallback
    except Exception as e:
        print(f"Error identifying diagram type with Ollama: {e}")
        # Check if it's a connection error to Ollama specifically
        if "failed to connect" in str(e).lower() or "connection refused" in str(e).lower():
             raise ConnectionError(f"Failed to connect to Ollama. Ensure Ollama is running and accessible. Details: {e}")
        return "Generic Process" # Fallback on other errors

def generate_diagram_data_with_ollama(diagram_type, text_content, cqqcoqp_data=None):
    """Generates structured diagram data (nodes, edges) using Ollama."""
    try:
        client = get_ollama_client()
        prompt = get_diagram_generation_prompt(diagram_type, text_content, cqqcoqp_data)
        
        print(f"\n--- Ollama Prompt for {diagram_type} ---")
        print(prompt[:1000] + "..." if len(prompt) > 1000 else prompt)
        print("--- End Ollama Prompt ---\n")

        response = client.chat(
            model=OLLAMA_MODEL,
            messages=[{'role': 'user', 'content': prompt}],
            format="json", # Request JSON output if model supports it (Llama3 does)
            options={'temperature': 0.3}
        )
        
        content = response['message']['content']
        print(f"\n--- Ollama Raw Response ---")
        print(content)
        print("--- End Ollama Raw Response ---\n")

        # Clean the response: sometimes LLMs wrap JSON in backticks or add explanations
        # A common pattern is ```json\n{...}\n```
        if content.strip().startswith("```json"):
            content = content.split("```json")[1].strip()
            if content.endswith("```"):
                content = content[:-3].strip()
        elif content.strip().startswith("```"):
            # If just ```{...}```
            content = content.strip()[3:-3].strip()

        diagram_data = json.loads(content)

        # Basic validation of the structure
        if not isinstance(diagram_data, dict) or \
           'nodes' not in diagram_data or \
           'edges' not in diagram_data or \
           not isinstance(diagram_data['nodes'], list) or \
           not isinstance(diagram_data['edges'], list):
            raise ValueError("Ollama output is not in the expected JSON format (missing nodes/edges list).")

        # Further validate node/edge structure if needed
        for node in diagram_data['nodes']:
            if not all(k in node for k in ['id', 'label', 'shape']):
                 raise ValueError(f"Node {node.get('id', 'Unknown')} is missing required keys (id, label, shape).")
        for edge in diagram_data['edges']:
            if not all(k in edge for k in ['source', 'target']):
                raise ValueError(f"Edge {edge} is missing required keys (source, target).")


        return diagram_data
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON from Ollama: {e}")
        print(f"Problematic content: {content}")
        raise ValueError(f"Ollama returned invalid JSON. Content: {content[:500]}...")
    except ConnectionError as e: # Propagate connection errors
        raise e
    except Exception as e:
        print(f"Error generating diagram data with Ollama: {e}")
        # Provide more context if possible
        error_message = f"Ollama processing error for {diagram_type}. Details: {e}"
        if 'content' in locals() and content: # if content variable exists
            error_message += f"\nOllama's (potentially partial) response: {content[:500]}..."
        raise RuntimeError(error_message)