document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('diagramForm');
    const loadingIndicator = document.getElementById('loadingIndicator');
    const errorMessageDiv = document.getElementById('errorMessage');
    const generateBtn = document.getElementById('generateBtn');

    const inputModeRadios = document.querySelectorAll('input[name="input_mode"]');
    const fileInputSection = document.getElementById('file_input_section');
    const textAreaSection = document.getElementById('text_area_section');
    const cqqcoqpFormSection = document.getElementById('cqqcoqp_form_section');

    function updateInputVisibility() {
        const selectedMode = document.querySelector('input[name="input_mode"]:checked').value;
        fileInputSection.style.display = selectedMode === 'file' ? 'block' : 'none';
        textAreaSection.style.display = selectedMode === 'text_area' ? 'block' : 'none';
        cqqcoqpFormSection.style.display = selectedMode === 'form' ? 'block' : 'none';
    }

    inputModeRadios.forEach(radio => {
        radio.addEventListener('change', updateInputVisibility);
    });
    updateInputVisibility(); // Initial call

    form.addEventListener('submit', async function (event) {
        event.preventDefault();
        loadingIndicator.style.display = 'block';
        errorMessageDiv.style.display = 'none';
        errorMessageDiv.textContent = '';
        generateBtn.disabled = true;

        const formData = new FormData(form);
        
        // Validate file input if file mode is selected
        const selectedMode = formData.get('input_mode');
        if (selectedMode === 'file') {
            const fileInput = document.getElementById('file_input');
            if (!fileInput.files || fileInput.files.length === 0) {
                showError('Please select a file for upload.');
                loadingIndicator.style.display = 'none';
                generateBtn.disabled = false;
                return;
            }
        } else if (selectedMode === 'text_area') {
            const textArea = document.getElementById('text_area_input');
            if (!textArea.value.trim()) {
                showError('Please enter some text in the text area.');
                loadingIndicator.style.display = 'none';
                generateBtn.disabled = false;
                return;
            }
        } else if (selectedMode === 'form') {
            const whatField = document.getElementById('cqq_what');
            if (!whatField.value.trim()) {
                showError('The "What?" field in CQQCOQP form cannot be empty.');
                loadingIndicator.style.display = 'none';
                generateBtn.disabled = false;
                return;
            }
        }


        try {
            const response = await fetch('/generate', {
                method: 'POST',
                body: formData
            });

            if (response.ok) {
                // Check content type to differentiate between file download and JSON error
                const contentType = response.headers.get("content-type");
                if (contentType && contentType.includes("application/vnd.jgraph.mxfile")) {
                    const blob = await response.blob();
                    const filenameHeader = response.headers.get('content-disposition');
                    let filename = 'diagram.drawio'; // Default
                    if (filenameHeader) {
                        const filenameMatch = filenameHeader.match(/filename="?([^"]+)"?/);
                        if (filenameMatch && filenameMatch.length > 1) {
                            filename = filenameMatch[1];
                        }
                    }
                    
                    const link = document.createElement('a');
                    link.href = URL.createObjectURL(blob);
                    link.download = filename;
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                    URL.revokeObjectURL(link.href); // Clean up
                } else if (contentType && contentType.includes("application/json")) {
                    // It's likely an error message from the server as JSON
                    const errorData = await response.json();
                    showError(errorData.error, errorData.details);
                } else {
                     // Unexpected response type
                    const textError = await response.text();
                    showError('Received an unexpected response from the server.', textError.substring(0, 300));
                }
            } else {
                // Handle HTTP errors (4xx, 5xx)
                const errorData = await response.json().catch(() => ({ error: `Server error: ${response.status}`, details: "Could not parse error response."}));
                showError(errorData.error || `Request failed with status: ${response.status}`, errorData.details);
            }
        } catch (error) {
            console.error('Error:', error);
            showError('An error occurred while sending the request.', error.message);
        } finally {
            loadingIndicator.style.display = 'none';
            generateBtn.disabled = false;
        }
    });

    function showError(message, details = '') {
        errorMessageDiv.innerHTML = `<strong>Error:</strong> ${message}${details ? '<br><small>' + details + '</small>' : ''}`;
        errorMessageDiv.style.display = 'block';
    }
});