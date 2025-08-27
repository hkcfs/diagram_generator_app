# app/diagram_configs.py

SUPPORTED_DIAGRAM_TYPES = [
    "Flowchart",
    "Organizational Chart",
    "BPMN Diagram (from CQQCOQP)",
    "Mind Map",
    "Generic Process", # Fallback
    # Add more keys as you implement them
]

# Default Ollama model
OLLAMA_MODEL = 'llama3.2:latest' # Or whatever model you are using

def get_diagram_type_prompt(text_content, available_types):
    # (This prompt can also be refined if auto-detection is poor,
    # but let's focus on the generation prompt first)
    return f"""
You are an expert in analyzing text and identifying the most suitable diagram type to represent its content.
Given the following text, choose the best diagram type from the provided list.
Focus on the structure, relationships, and purpose implied by the text.
If the text describes a sequence of steps, actions, and decisions, "Flowchart" is often appropriate.

Available Diagram Types:
{', '.join(available_types)}

Text Content (first 2000 characters):
---
{text_content[:2000]}
---

Based on the text, the most suitable diagram type is:
(Respond with ONLY the name of the diagram type from the list above)
"""

def get_diagram_generation_prompt(diagram_type, text_content, cqqcoqp_data=None):
    common_instructions = """
    Generate a JSON representation for the diagram. The JSON MUST have a 'nodes' list and an 'edges' list.
    - Each node in the 'nodes' list must be an object with at least these three keys:
      1. 'id': A unique string identifier for the node (e.g., "node1", "activityA", "step_submit_form").
      2. 'label': The text to display on the shape (e.g., "User submits form", "Data Valid?").
      3. 'shape': The type of shape (e.g., "rectangle", "ellipse", "diamond").
    - Each edge in the 'edges' list must be an object with at least these two keys:
      1. 'source': The 'id' of the source node for the arrow.
      2. 'target': The 'id' of the target node for the arrow.
    - Edges can optionally have a 'label' key for text on the arrow (e.g., "Yes", "No").
    - Node labels should be concise yet informative, directly reflecting the text.
    - Infer sequences, hierarchies, and connections logically from the input text.
    - DO NOT invent steps or entities not mentioned in the text. Stick to the provided information.
    """

    if cqqcoqp_data:
        text_content = f"""
        CQQCOQP Data:
        Who: {cqqcoqp_data.get('who', 'N/A')}
        What: {cqqcoqp_data.get('what', 'N/A')}
        Where: {cqqcoqp_data.get('where', 'N/A')}
        When: {cqqcoqp_data.get('when', 'N/A')}
        How: {cqqcoqp_data.get('how', 'N/A')}
        How much: {cqqcoqp_data.get('how_much', 'N/A')}
        Why: {cqqcoqp_data.get('why', 'N/A')}

        Task: Generate a diagram based on this CQQCOQP input.
        """
        diagram_type = "BPMN Diagram (from CQQCOQP)"

    prompt = f"""
You are an expert diagramming assistant. Your task is to create a {diagram_type} based on the provided text.
{common_instructions}
"""

    if diagram_type == "Flowchart":
        prompt += """
        For Flowcharts, you MUST follow these specific instructions:
        1.  Start: Identify a clear 'Start' point for the process. Create a node for it.
            Shape: 'ellipse'. Label: "Start". ID: "start_node".
        2.  Process Steps: For each distinct action or step described in the text (e.g., "User submits a request form", "System validates data"), create a separate node.
            Shape: 'rectangle'. Label: Use the text of the step. IDs should be unique like "step1_submit", "step2_validate".
        3.  Decisions/Conditions: When the text describes a condition or a decision point (e.g., "If data is valid", "If approved"), create a decision node.
            Shape: 'diamond'. Label: The question (e.g., "Data Valid?", "Request Approved?"). ID: "decision1_validation".
        4.  Decision Outcomes: From each decision 'diamond', there MUST be at least two outgoing edges representing the different outcomes (e.g., "Yes"/"No", "Valid"/"Invalid").
            Label these edges appropriately (e.g., edge label "Yes", edge label "No").
        5.  Connections: Connect all nodes sequentially using edges to reflect the process flow.
            - A step usually flows to the next step or to a decision node.
            - Outcomes from a decision node flow to their respective next steps.
        6.  Actors: If actors (like 'User', 'System', 'Approver') are mentioned performing an action, include them in the node's label. For example: "User: Submits form", "System: Validates data".
        7.  End: Identify a clear 'End' point (or multiple end points if the process branches and terminates differently). Create a node for it.
            Shape: 'ellipse'. Label: "End". ID: "end_node". (If multiple ends, use "end_node1", "end_node2", etc.)
        8.  Completeness: Ensure all steps and conditions mentioned in the input text are represented in the diagram. Do not omit information.

        Example Input Text Snippet: "1. User submits form. 2. System checks form. 3. If form is OK, process it. Else, show error."
        Expected Node/Edge fragments for this snippet:
        Node: {"id": "start_node", "label": "Start", "shape": "ellipse"}
        Node: {"id": "step1_user_submits", "label": "User: Submits form", "shape": "rectangle"}
        Node: {"id": "step2_system_checks", "label": "System: Checks form", "shape": "rectangle"}
        Node: {"id": "decision1_form_ok", "label": "Form OK?", "shape": "diamond"}
        Node: {"id": "step3_process_it", "label": "System: Process it", "shape": "rectangle"}
        Node: {"id": "step4_show_error", "label": "System: Show error", "shape": "rectangle"}
        Node: {"id": "end_node", "label": "End", "shape": "ellipse"}
        Edge: {"source": "start_node", "target": "step1_user_submits"}
        Edge: {"source": "step1_user_submits", "target": "step2_system_checks"}
        Edge: {"source": "step2_system_checks", "target": "decision1_form_ok"}
        Edge: {"source": "decision1_form_ok", "target": "step3_process_it", "label": "Yes"}
        Edge: {"source": "decision1_form_ok", "target": "step4_show_error", "label": "No"}
        Edge: {"source": "step3_process_it", "target": "end_node"}
        Edge: {"source": "step4_show_error", "target": "end_node"} (or connect to a common subsequent step if applicable)

        Adhere strictly to this structure and detail level for Flowcharts.
        """
    elif diagram_type == "Organizational Chart":
        prompt += """
        For Organizational Charts:
        - Represent entities (people, roles, departments) as nodes. Shape: 'rectangle'.
        - Edges represent reporting lines or hierarchical relationships. Do not label edges unless the label adds critical information not clear from hierarchy.
        - The JSON structure should reflect the hierarchy. Aim for a top-down structure.
        - Node IDs should be unique (e.g., "ceo", "cto_role"). Labels should contain the role/name.
        Example Node: {"id": "ceo", "label": "CEO\nJohn Doe", "shape": "rectangle"}
        Example Edge (CTO reports to CEO): {"source": "ceo", "target": "cto"}
        """
    elif diagram_type == "BPMN Diagram (from CQQCOQP)":
        prompt += """
        For BPMN from CQQCOQP:
        - The 'What' field is the primary task. Create a Start Event, then this Task, then an End Event.
        - 'Who' can be a lane/pool if multiple distinct roles are clearly defined in the 'Who' field for DIFFERENT tasks, or simply part of the task label (e.g., "Task X (Performed by: [Who])"). For simple CQQCOQP, including in label is easier.
        - 'When' can inform sequence if 'What' implies multiple sub-steps.
        - Use 'event_start' shape for Start Event (label: "Start").
        - Use 'task' shape for tasks/activities (label from 'What', potentially with 'Who').
        - Use 'event_end' shape for End Event (label: "End").
        - If 'When' or 'What' clearly describes a decision point leading to different outcomes, you can introduce a 'gateway' (diamond shape). For a single CQQCOQP entry, a linear flow (Start -> Task -> End) is most common.
        Example Node (Task): {"id": "task_process_application", "label": "Process Application (Responsible: Clerk)", "shape": "task"}
        """
    elif diagram_type == "Mind Map":
        prompt += """
        For Mind Maps:
        - Identify a central 'main_idea' or 'topic'. Shape: 'ellipse' or 'rounded_rectangle'.
        - Branching 'sub_ideas' or 'sub_topics' connect to the central topic or other sub_topics. Shape: usually 'rectangle' or 'rounded_rectangle'.
        - Edges are typically simple connectors without labels, showing association.
        Example Node (Central): {"id": "main_idea_node", "label": "Main Idea", "shape": "ellipse"}
        Example Node (Branch): {"id": "sub_idea_node1", "label": "Sub-Idea 1", "shape": "rectangle"}
        Example Edge: {"source": "main_idea_node", "target": "sub_idea_node1"}
        """
    else: # Generic Process or fallback
        prompt += """
        For this Generic Process diagram:
        - Identify key entities, high-level steps, or main concepts as nodes. Default shape: 'rectangle'.
        - Identify significant relationships or flows between these as edges.
        - Try to create a coherent structure based on the most prominent elements in the text.
        """

    prompt += f"""
    Input Text/Data to be diagrammed:
    ---
    {text_content[:3500]}
    ---
    Now, generate the JSON output for the {diagram_type} strictly following all instructions above.
    The JSON output must start with {{ and end with }}. Do not include any other text before or after the JSON object.
    JSON Output:
    """
    return prompt