from flask import Flask, request, render_template, jsonify, send_file, Response
import os
import io
import traceback
import json

from app.file_parser import parse_txt, parse_docx, parse_xlsx
from app.ollama_handler import identify_diagram_type, generate_diagram_data_with_ollama
from app.drawio_generator import create_drawio_xml
from app.diagram_configs import SUPPORTED_DIAGRAM_TYPES

app = Flask(__name__)
# It's good practice to set a secret key, though not strictly necessary for this local app if not using sessions.
app.secret_key = os.urandom(24)

@app.route('/')
def index():
    return render_template('index.html', supported_diagram_types=SUPPORTED_DIAGRAM_TYPES)

@app.route('/generate', methods=['POST'])
def generate_diagram():
    try:
        input_mode = request.form.get('input_mode')
        text_content = ""
        cqqcoqp_data = None
        filename_base = "diagram"

        if input_mode == 'file':
            if 'file_input' not in request.files:
                return jsonify({"error": "No file part"}), 400
            file = request.files['file_input']
            if file.filename == '':
                return jsonify({"error": "No selected file"}), 400
            
            filename_base = os.path.splitext(file.filename)[0]
            file_content_bytes = file.read()
            
            if file.filename.endswith('.txt'):
                text_content = parse_txt(file_content_bytes)
            elif file.filename.endswith('.docx'):
                text_content = parse_docx(file_content_bytes)
            elif file.filename.endswith('.xlsx'):
                text_content = parse_xlsx(file_content_bytes)
            else:
                return jsonify({"error": "Unsupported file type. Please use .txt, .docx, or .xlsx."}), 400
        
        elif input_mode == 'form':
            cqqcoqp_data = {
                "who": request.form.get('cqq_who'),
                "what": request.form.get('cqq_what'),
                "where": request.form.get('cqq_where'),
                "when": request.form.get('cqq_when'),
                "how": request.form.get('cqq_how'),
                "how_much": request.form.get('cqq_how_much'),
                "why": request.form.get('cqq_why')
            }
            # Combine CQQCOQP data into a text representation for diagram generation
            # The prompt itself will structure this, but having a combined text is useful.
            text_content = f"CQQCOQP Input: Who: {cqqcoqp_data['who']}, What: {cqqcoqp_data['what']}, Where: {cqqcoqp_data['where']}, When: {cqqcoqp_data['when']}, How: {cqqcoqp_data['how']}, How much: {cqqcoqp_data['how_much']}, Why: {cqqcoqp_data['why']}"
            filename_base = "cqqcoqp_diagram"

        elif input_mode == 'text_area':
            text_content = request.form.get('text_area_input')
            if not text_content or text_content.strip() == "":
                 return jsonify({"error": "Text area input is empty."}), 400
            filename_base = "text_input_diagram"
        else:
            return jsonify({"error": "Invalid input mode"}), 400

        if not text_content and not cqqcoqp_data: # Should not happen if logic above is correct
            return jsonify({"error": "No content to process."}), 400

        # 1. Identify diagram type (or use user's choice)
        user_selected_diagram_type = request.form.get('diagram_type_select')
        if user_selected_diagram_type and user_selected_diagram_type != "auto_detect":
            diagram_type = user_selected_diagram_type
            print(f"User selected diagram type: {diagram_type}")
        elif cqqcoqp_data: # If CQQCOQP form, usually implies a process/BPMN
            diagram_type = "BPMN Diagram (from CQQCOQP)"
            print(f"CQQCOQP input, defaulting to diagram type: {diagram_type}")
        else:
            print("Attempting to auto-detect diagram type...")
            diagram_type = identify_diagram_type(text_content)
            print(f"Auto-detected diagram type: {diagram_type}")

        # 2. Generate structured diagram data using Ollama
        print(f"Generating diagram data for type: {diagram_type}")
        diagram_data_json = generate_diagram_data_with_ollama(diagram_type, text_content, cqqcoqp_data)
        
        # 3. Convert structured data to .drawio XML
        print("Generating .drawio XML...")
        drawio_xml_output = create_drawio_xml(diagram_data_json, diagram_type)
        
        # 4. Return the .drawio file
        output_filename = f"{filename_base}_{diagram_type.lower().replace(' ', '_')}.drawio"

        return Response(
            drawio_xml_output,
            mimetype="application/vnd.jgraph.mxfile", # Correct MIME type for .drawio
            headers={"Content-Disposition": f"attachment;filename={output_filename}"}
        )

    except ConnectionError as e: # Specific handling for Ollama connection issues
        print(f"Ollama Connection Error: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e), "details": "Please ensure Ollama is running, the model is pulled, and OLLAMA_HOST is correctly set if running in Docker."}), 503 # Service Unavailable
    except (ValueError, RuntimeError, json.JSONDecodeError) as e: # Errors from Ollama processing or JSON issues
        print(f"Processing Error: {e}")
        traceback.print_exc()
        return jsonify({"error": "Error processing your request with AI.", "details": str(e)}), 500
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        traceback.print_exc()
        return jsonify({"error": "An unexpected error occurred on the server.", "details": str(e)}), 500

if __name__ == '__main__':
    # Port 5000 is default for Flask. If running in Docker, this will be mapped.
    # Host 0.0.0.0 makes it accessible from outside the container (if mapped)
    app.run(debug=True, host='0.0.0.0', port=5000)