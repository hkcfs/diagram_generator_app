# Text to Draw.io Diagram Assistant

This application transforms textual descriptions, Office files (.txt, .docx, .xlsx), or structured CQQCOQP data into `.drawio` diagram files using a locally running Ollama instance with a Large Language Model (LLM) like Llama 3.

## Features

*   **Multiple Input Modes:**
    *   File Upload: Supports `.txt`, `.docx`, and `.xlsx` files.
    *   Direct Text Input: Paste or type your description.
    *   CQQCOQP Form: Structured input for process mapping.
*   **AI-Powered Diagram Generation:**
    *   Utilizes Ollama and an LLM to understand input and generate diagram structures.
    *   Attempts to auto-detect the most suitable diagram type.
    *   Allows manual selection of diagram type.
*   **Supported Diagram Types:**
    *   Flowchart
    *   Organizational Chart
    *   BPMN Diagram (from CQQCOQP input)
    *   Mind Map
    *   Generic Process (fallback)
*   **Draw.io Output:** Generates `.drawio` files that can be directly opened and edited in diagrams.net (draw.io).
*   **Dockerized:** Easy to set up and run using Docker and Docker Compose.

## Prerequisites

1.  **Docker and Docker Compose:**
    *   Install Docker Desktop (which includes Docker Compose) from [https://www.docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop). The `run_docker.ps1` script (for Windows) can help with this.
2.  **Ollama:**
    *   The application uses a Dockerized Ollama service defined in `docker-compose.yaml`.
    *   Alternatively, you can have Ollama running locally or accessible on your network. If so, you might need to adjust `OLLAMA_HOST` in `docker-compose.yaml` (for the `diagram_app` service).
3.  **Ollama Model:**
    *   You need to have an LLM pulled into your Ollama instance. The default model is `llama3.2:latest` (configurable in `app/diagram_configs.py`).
    *   The `run_docker.ps1` script will attempt to pull this model. You can also do it manually (see Setup).

## Setup and Running

1.  **Clone the Repository (if you haven't already):**
    ```bash
    git clone <repository-url>
    cd <repository-folder>
    ```

2.  **Configure Ollama Model (Optional):**
    *   The default model is `llama3.2:latest`.
    *   To change it, edit `OLLAMA_MODEL` in `app/diagram_configs.py`.
    *   Ensure the chosen model is pulled into your Ollama instance (see step 4).

3.  **Run with Docker Compose (Recommended method using script for Windows):**
    *   **Windows:**
        *   Open PowerShell as Administrator.
        *   Navigate to the project directory.
        *   Execute the `run_docker.ps1` script:
            ```powershell
            .\run_docker.ps1
            ```
        *   This script will check for Docker, attempt to install it via Winget if missing, start the Ollama service, pull the required LLM, and then build and start the application.
    *   **Other OS / Manual Docker Compose:**
        *   Open a terminal in the project root directory.
        *   Run:
            ```bash
            docker-compose up -d --build
            ```
        *   The `-d` flag runs the containers in detached mode.
        *   The first time you run this, Docker will download the `ollama/ollama` image and build the `diagram_app` image, which might take some time.

4.  **Ensure LLM Model is Available in Ollama (if not using `run_docker.ps1` or for verification):**
    *   The `run_docker.ps1` script (for Windows) attempts to pull the required model (default `llama3.2:latest`) into the Ollama service automatically.
    *   If you are setting up manually or need to verify/troubleshoot:
        *   Once the `ollama_service` container is running (check with `docker ps`), execute:
            ```bash
            docker exec -it ollama_service ollama pull llama3.2:latest
            ```
            (Replace `llama3.2:latest` if you configured a different model in `app/diagram_configs.py`).
        *   You can check available models inside the Ollama container with:
            ```bash
            docker exec -it ollama_service ollama list
            ```

5.  **Access the Application:**
    *   Open your web browser and go to: `http://localhost:5001` (as configured in `docker-compose.yaml`).

## Usage

1.  **Open the Web Interface:** Navigate to `http://localhost:5001`.
2.  **Select Input Mode:**
    *   **File Upload:** Choose this to upload `.txt`, `.docx`, or `.xlsx` files.
    *   **Plain Text Input:** Choose this to type or paste text directly into a textarea.
    *   **CQQCOQP Form:** Choose this to fill out a structured form (Who, What, Where, When, How, How much, Why). This mode typically generates a BPMN-like diagram.
3.  **Provide Input:**
    *   If **File Upload**, click "Choose File" and select your file.
    *   If **Plain Text Input**, type or paste your content into the textarea.
    *   If **CQQCOQP Form**, fill in the relevant fields. The "What?" field is usually the most important.
4.  **Select Diagram Type (Optional):**
    *   By default, the application will try to "Auto-Detect" the best diagram type based on your input.
    *   You can manually select a specific diagram type from the dropdown if you prefer.
5.  **Generate Diagram:** Click the "Generate Diagram" button.
6.  **Download:**
    *   Processing may take a few moments. A loading indicator will be shown.
    *   If successful, a `.drawio` file will be automatically downloaded by your browser.
    *   If an error occurs, an error message will be displayed on the page.

## Input Examples

*   **Flowchart:** "User submits login form. System verifies credentials. If valid, redirect to dashboard. If invalid, show error message."
*   **Organizational Chart:** "Acme Corp is led by CEO Jane. CTO John and COO Mike report to Jane. Engineering Lead Alice reports to John."
*   **Mind Map:** "Central Idea: Project Phoenix. Key Areas: Development, Marketing, Finance. Development sub-topics: Frontend, Backend, Database."

See the `input_templates/` directory for basic templates.

## Troubleshooting

*   **"Failed to connect to Ollama" / "Ollama Connection Error":**
    *   Ensure the Ollama service is running. Check with `docker ps`. You should see `ollama_service` running.
    *   If `run_docker.ps1` was used, it should have started Ollama. If Ollama is run outside compose, ensure `OLLAMA_HOST` in `docker-compose.yaml` (for the `diagram_app` service) points to the correct address (e.g., `http://host.docker.internal:11434` for Docker Desktop on Windows/Mac if Ollama is on host).
    *   Make sure the LLM (e.g., `llama3.2:latest`) is pulled into Ollama: `docker exec -it ollama_service ollama list`.
*   **"Service Unavailable" or "Error processing your request with AI":**
    *   This can also be an Ollama issue. Check Ollama logs: `docker logs ollama_service`.
    *   The model might not be fully loaded or might be having issues.
    *   The input text might be too complex or ambiguous for the current prompts/model.
*   **Diagram quality is poor / JSON is malformed:**
    *   The LLM's output can be imperfect. Try re-generating.
    *   Refine prompts in `app/diagram_configs.py`.
    *   Experiment with different Ollama models (update `OLLAMA_MODEL` in `app/diagram_configs.py` and pull the model).
*   **Long processing times:**
    *   LLM inference is resource-intensive. Performance depends on hardware and model size.
*   **`run_docker.ps1` script issues:**
    *   Ensure you run it as Administrator.
    *   If Docker Desktop installation via Winget fails, install it manually from the Docker website.

## Project Structure

```
.
├── Dockerfile                # Dockerfile for the Flask application
├── docker-compose.yaml       # Docker Compose file for services (app + Ollama)
├── requirements.txt          # Python dependencies
├── app/                      # Main application folder
│   ├── __init__.py
│   ├── main.py               # Flask application routes and logic
│   ├── ollama_handler.py     # Handles interaction with Ollama
│   ├── diagram_configs.py    # Prompts, supported types, Ollama model config
│   ├── drawio_generator.py   # Generates .drawio XML
│   ├── file_parser.py        # Parses input files (.txt, .docx, .xlsx)
│   ├── static/               # CSS and JavaScript files
│   └── templates/            # HTML templates
├── input_templates/          # Example input file templates
├── example_outputs/          # Example .drawio outputs
├── README.md                 # This file
└── run_docker.ps1            # PowerShell script to help run (Windows)
```

## Customization

*   **Changing the LLM:**
    1.  Modify `OLLAMA_MODEL` in `app/diagram_configs.py`.
    2.  Ensure this model is pulled into your Ollama instance.
    3.  Restart the `diagram_app` service: `docker-compose restart diagram_app_service`.
*   **Adding/Modifying Diagram Types:**
    1.  Add new type to `SUPPORTED_DIAGRAM_TYPES` in `app/diagram_configs.py`.
    2.  Add corresponding prompt in `get_diagram_generation_prompt`.
    3.  Update frontend (`app/templates/index.html`) if needed.
    4.  Consider changes in `app/drawio_generator.py` for styling/layout.
*   **Improving Prompts:**
    *   Experiment with prompts in `app/diagram_configs.py`.
*   **Enhancing Draw.io Output:**
    *   Improve layout algorithm in `app/drawio_generator.py`. Add shape styles.

---
