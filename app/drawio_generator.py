import xml.etree.ElementTree as ET
import uuid

# Define some basic styles for shapes (can be expanded)
SHAPE_STYLES = {
    "rectangle": "rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;",
    "ellipse": "shape=ellipse;perimeter=ellipsePerimeter;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;",
    "diamond": "shape=rhombus;perimeter=rhombusPerimeter;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;",
    "circle": "shape=ellipse;perimeter=ellipsePerimeter;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;", # alias for ellipse
    "rounded_rectangle": "rounded=1;whiteSpace=wrap;html=1;arcSize=10;fillColor=#ffffff;strokeColor=#000000;",
    # BPMN specific - these are just examples, draw.io has more complex BPMN shapes
    "task": "shape=rectangle;rounded=1;whiteSpace=wrap;html=1;arcSize=20;fillColor=#dae8fc;strokeColor=#6c8ebf;",
    "event_start": "shape=ellipse;perimeter=ellipsePerimeter;whiteSpace=wrap;html=1;fillColor=#cdeb8b;strokeColor=#36790d;",
    "event_end": "shape=ellipse;perimeter=ellipsePerimeter;whiteSpace=wrap;html=1;strokeWidth=3;fillColor=#ffb3ba;strokeColor=#b30000;",
    "gateway": "shape=rhombus;perimeter=rhombusPerimeter;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;",
    # Default
    "default": "rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;"
}

DEFAULT_NODE_WIDTH = 120
DEFAULT_NODE_HEIGHT = 60
DEFAULT_HORIZONTAL_SPACING = 80
DEFAULT_VERTICAL_SPACING = 60

def create_drawio_xml(diagram_data, diagram_type="Flowchart"):
    """
    Generates a .drawio XML string from structured diagram data.
    diagram_data is expected to be a dictionary with 'nodes' and 'edges'.
    Each node: {'id': str, 'label': str, 'shape': str (maps to SHAPE_STYLES key)}
    Each edge: {'source': str (node_id), 'target': str (node_id), 'label': str (optional)}
    """
    mxfile = ET.Element("mxfile", host="app.diagrams.net", type="device")
    diagram = ET.SubElement(mxfile, "diagram", id=str(uuid.uuid4()), name="Page-1")
    mx_graph_model = ET.SubElement(diagram, "mxGraphModel", dx="1500", dy="1000", grid="1", gridSize="10", guides="1", tooltips="1", connect="1", arrows="1", fold="1", page="1", pageScale="1", pageWidth="1654", pageHeight="2336", math="0", shadow="0")
    root = ET.SubElement(mx_graph_model, "root")

    # Default parent cells
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    nodes_map = {node['id']: node for node in diagram_data.get('nodes', [])}
    edges = diagram_data.get('edges', [])

    # Basic layouting (very simplified)
    # This needs to be much smarter for good results across different diagram types.
    # For now, a simple linear or slightly branched layout.

    # Store generated cell IDs for edges
    generated_cell_ids = {}

    current_x = 50
    current_y = 50

    # Specific layout strategy can be chosen based on diagram_type
    if diagram_type == "Organizational Chart":
        # Very basic tree layout (assumes edges define parent-child)
        # This is a placeholder for a real tree layout algorithm.
        # For now, it will just list them. A proper org chart needs hierarchical placement.
        # Ollama ideally should provide parent_id for org charts for easier tree building.
        # Let's assume a simple top-down layout for now.
        # TODO: Implement a better tree layout algorithm if time permits or rely on user to rearrange.
        # For now, falls back to generic layout.
        pass # Will use generic layout for now

    # Generic sequential layout (can be improved)
    node_positions = {}

    # First pass: Place nodes
    node_count = len(nodes_map)
    cols = int(node_count**0.5) + 1

    idx = 0
    for node_id, node_data in nodes_map.items():
        cell_id = f"cell-{node_id}-{uuid.uuid4().hex[:6]}"
        generated_cell_ids[node_id] = cell_id

        label = node_data.get('label', 'No Label')
        shape_key = node_data.get('shape', 'rectangle').lower()
        style = SHAPE_STYLES.get(shape_key, SHAPE_STYLES['default'])

        # Simple grid layout attempt
        x = current_x + (idx % cols) * (DEFAULT_NODE_WIDTH + DEFAULT_HORIZONTAL_SPACING)
        y = current_y + (idx // cols) * (DEFAULT_NODE_HEIGHT + DEFAULT_VERTICAL_SPACING)
        node_positions[node_id] = {'x': x, 'y': y, 'width': DEFAULT_NODE_WIDTH, 'height': DEFAULT_NODE_HEIGHT}

        node_el = ET.SubElement(root, "mxCell", id=cell_id, value=str(label), style=style, vertex="1", parent="1")

        # Corrected line: Pass attributes including 'as' as a dictionary
        geometry_attribs = {
            "x": str(x),
            "y": str(y),
            "width": str(DEFAULT_NODE_WIDTH),
            "height": str(DEFAULT_NODE_HEIGHT),
            "as": "geometry"
        }
        ET.SubElement(node_el, "mxGeometry", **geometry_attribs)

        idx += 1

    # Second pass: Place edges
    for i, edge_data in enumerate(edges):
        source_id = edge_data.get('source')
        target_id = edge_data.get('target')
        edge_label = edge_data.get('label', '')

        source_cell_id = generated_cell_ids.get(source_id)
        target_cell_id = generated_cell_ids.get(target_id)

        if not source_cell_id or not target_cell_id:
            print(f"Warning: Skipping edge due to missing source/target node: {source_id} -> {target_id}")
            continue

        edge_id = f"edge-{i}-{uuid.uuid4().hex[:6]}"
        # Basic edge style. For complex routing, edgeStyle might be orthogonalEdgeStyle etc.
        edge_style_parts = ["edgeStyle=none", "html=1", "rounded=0", "jettySize=auto", "orthogonalLoop=1"]
        # Add entry/exit points to try and make arrows connect to shape borders not centers
        # This can be improved by calculating specific connection points.
        # Default: exit bottom, enter top
        edge_style_parts.extend(["exitX=0.5;exitY=1;","entryX=0.5;entryY=0;"])

        # If source is to the left of target, might adjust exit/entry
        if source_id in node_positions and target_id in node_positions:
            s_pos = node_positions[source_id]
            t_pos = node_positions[target_id]
            # Clear default entry/exit before adding specific ones
            edge_style_parts = [part for part in edge_style_parts if not part.startswith("entryX=") and not part.startswith("exitX=")]

            if s_pos['x'] + s_pos['width'] < t_pos['x']: # Source is to the left of target with a gap
                 edge_style_parts.extend(["exitX=1;exitY=0.5;","entryX=0;entryY=0.5;"]) # Exit right, enter left
            elif s_pos['x'] > t_pos['x'] + t_pos['width']: # Source is to the right of target with a gap
                 edge_style_parts.extend(["exitX=0;exitY=0.5;","entryX=1;entryY=0.5;"]) # Exit left, enter right
            elif s_pos['y'] + s_pos['height'] < t_pos['y']: # Source is above target with a gap
                 edge_style_parts.extend(["exitX=0.5;exitY=1;","entryX=0.5;entryY=0;"]) # Exit bottom, enter top
            elif s_pos['y'] > t_pos['y'] + t_pos['height']: # Source is below target with a gap
                 edge_style_parts.extend(["exitX=0.5;exitY=0;","entryX=0.5;entryY=1;"]) # Exit top, enter bottom
            else: # Nodes are largely overlapping or inline, use a default horizontal/vertical connection
                 if s_pos['x'] < t_pos['x']: # Source is generally left
                      edge_style_parts.extend(["exitX=1;exitY=0.5;","entryX=0;entryY=0.5;"]) # Exit right, enter left
                 else: # Source is generally right
                      edge_style_parts.extend(["exitX=0;exitY=0.5;","entryX=1;entryY=0.5;"]) # Exit left, enter right


        edge_style = ";".join(edge_style_parts)

        edge_el = ET.SubElement(root, "mxCell", id=edge_id, value=str(edge_label), style=edge_style, edge="1", parent="1", source=source_cell_id, target=target_cell_id)
        # Corrected line: Pass attributes including 'as' as a dictionary
        geometry_attribs_edge = {
            "relative": "1",
            "as": "geometry"
        }
        ET.SubElement(edge_el, "mxGeometry", **geometry_attribs_edge)


    return ET.tostring(mxfile, encoding="unicode")