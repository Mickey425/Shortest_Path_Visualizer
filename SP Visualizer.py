import sys
import pandas as pd
import networkx as nx
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import heapq

class SPPVisualizer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.graph = None
        self.pos = None  # For node positions
        self.steps = []
        self.current_step = 0
        self.final_path = []
        self.total_distance = 0
        self.animation_timer = None
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle("Shortest Path Algorithm Visualizer - Road Network")
        self.setGeometry(100, 100, 1400, 900)
        
        # Create central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QHBoxLayout(central_widget)
        
        # Left panel for controls
        self.control_panel = self.create_control_panel()
        layout.addWidget(self.control_panel)

        # Right panel for graph visualization
        self.graph_view = QGraphicsView()
        self.graph_scene = QGraphicsScene()
        self.graph_view.setScene(self.graph_scene)
        self.graph_view.setRenderHint(QPainter.Antialiasing)  # Smooth rendering
        layout.addWidget(self.graph_view)

    def create_control_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(10)
        
        # File input
        file_group = QGroupBox("Graph Input")
        file_layout = QVBoxLayout(file_group)
        
        self.file_label = QLabel("No file selected")
        self.file_label.setWordWrap(True)
        btn_browse = QPushButton("Browse CSV")
        btn_browse.clicked.connect(self.load_csv)
        file_layout.addWidget(self.file_label)
        file_layout.addWidget(btn_browse)
        
        # Graph info display
        self.graph_info_label = QLabel("No graph loaded")
        self.graph_info_label.setWordWrap(True)
        file_layout.addWidget(self.graph_info_label)
        
        # Algorithm selection
        algo_group = QGroupBox("Algorithm Selection")
        algo_layout = QVBoxLayout(algo_group)
        
        self.algo_combo = QComboBox()
        self.algo_combo.addItems(["Dijkstra", "Bellman-Ford"])
        algo_layout.addWidget(QLabel("Select Algorithm:"))
        algo_layout.addWidget(self.algo_combo)
        
        # Node selection
        node_group = QGroupBox("Path Selection")
        node_layout = QGridLayout(node_group)
        
        node_layout.addWidget(QLabel("From Node:"), 0, 0)
        self.from_combo = QComboBox()
        node_layout.addWidget(self.from_combo, 0, 1)
        
        node_layout.addWidget(QLabel("To Node:"), 1, 0)
        self.to_combo = QComboBox()
        node_layout.addWidget(self.to_combo, 1, 1)
        
        # Speed control
        speed_layout = QHBoxLayout()
        speed_layout.addWidget(QLabel("Animation Speed:"))
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setMinimum(100)
        self.speed_slider.setMaximum(2000)
        self.speed_slider.setValue(500)
        self.speed_slider.setTickPosition(QSlider.TicksBelow)
        speed_layout.addWidget(self.speed_slider)
        
        # Control buttons
        button_layout = QHBoxLayout()
        btn_execute = QPushButton("Find Shortest Path")
        btn_execute.clicked.connect(self.execute_algorithm)
        btn_reset = QPushButton("Reset")
        btn_reset.clicked.connect(self.reset_visualization)
        button_layout.addWidget(btn_execute)
        button_layout.addWidget(btn_reset)
        
        # Results display
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setMaximumHeight(300)
        
        # Add all to main layout
        layout.addWidget(file_group)
        layout.addWidget(algo_group)
        layout.addWidget(node_group)
        layout.addLayout(speed_layout)
        layout.addLayout(button_layout)
        layout.addWidget(QLabel("Algorithm Steps:"))
        layout.addWidget(self.results_text)
        layout.addStretch()
        
        return panel

    def load_csv(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Graph CSV", "", "CSV Files (*.csv)")
        
        if file_path:
            try:
                df = pd.read_csv(file_path)
                
                # Check for expected columns (support multiple naming conventions)
                expected_columns_variants = [
                    ['node1', 'node2', 'length'],  #common alternative format
                    ['node_x', 'node_y', 'distance'],  # Original format
                    ['source', 'target', 'weight'],  # common alternative
                    ['from', 'to', 'weight']  # common alternative
                ]
                
                found_columns = None
                for cols in expected_columns_variants:
                    if all(col in df.columns for col in cols):
                        found_columns = cols
                        break
                
                if not found_columns:
                    QMessageBox.warning(self, "Error", 
                        "CSV must contain columns like: node1, node2, length OR node_x, node_y, distance")
                    return
                
                # Rename columns to standard names for internal use
                column_mapping = {
                    found_columns[0]: 'node_x',
                    found_columns[1]: 'node_y', 
                    found_columns[2]: 'distance'
                }
                df = df.rename(columns=column_mapping)
                
                self.create_graph_from_csv(df, file_path)
                self.file_label.setText(f"Loaded: {file_path.split('/')[-1]}")
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load CSV: {str(e)}")
    
    def create_graph_from_csv(self, df, file_path):
        self.graph = nx.Graph()
        
        # Add edges with weights
        for _, row in df.iterrows():
            self.graph.add_edge(row['node_x'], row['node_y'], weight=row['distance'])
        
        # Create layout - use spring layout but with larger scale for better spacing
        self.pos = nx.spring_layout(self.graph, k=2, iterations=50, seed=42)
        
        # Update node selection combos
        self.update_node_combos()
        
        # Update graph info
        num_nodes = len(self.graph.nodes())
        num_edges = len(self.graph.edges())
        self.graph_info_label.setText(f"Graph: {num_nodes} nodes, {num_edges} edges")
        
        # Draw initial graph
        self.draw_graph()
        
        print(f"Successfully loaded graph with {num_nodes} nodes and {num_edges} edges")
        
    def update_node_combos(self):
        if self.graph:
            nodes = sorted(list(self.graph.nodes()), key=lambda x: int(x.split('_')[-1]) if '_' in x else x)
            self.from_combo.clear()
            self.to_combo.clear()
            self.from_combo.addItems(nodes)
            self.to_combo.addItems(nodes)

    def draw_graph(self, path=None, current_node=None):
        self.graph_scene.clear()
        
        if not self.graph:
            return
            
        # Calculate scene dimensions
        scene_width = self.graph_view.width() - 50
        scene_height = self.graph_view.height() - 50
        
        # Draw edges
        for edge in self.graph.edges():
            node1, node2 = edge
            x1, y1 = self.pos[node1]
            x2, y2 = self.pos[node2]
            
            # Scale coordinates for display
            x1, y1 = x1 * scene_width * 0.4 + scene_width * 0.5, y1 * scene_height * 0.4 + scene_height * 0.5
            x2, y2 = x2 * scene_width * 0.4 + scene_width * 0.5, y2 * scene_height * 0.4 + scene_height * 0.5
            
            pen = QPen(QColor(100, 100, 100), 1)
            
            # Highlight path edges
            if path and ((node1, node2) in path or (node2, node1) in path):
                pen = QPen(QColor(255, 0, 0), 3)
            
            line = self.graph_scene.addLine(x1, y1, x2, y2, pen)
            
            # Add weight label (only for shorter edges to avoid clutter)
            edge_length = ((x2 - x1)**2 + (y2 - y1)**2)**0.5
            if edge_length > 80:  # Only show weights for longer edges
                weight = self.graph[node1][node2]['weight']
                text = self.graph_scene.addText(f"{weight:.1f}")
                text.setDefaultTextColor(QColor(0, 100, 0))
                text.setPos((x1 + x2) / 2 - 15, (y1 + y2) / 2 - 8)
        
        # Draw nodes
        for node in self.graph.nodes():
            x, y = self.pos[node]
            x, y = x * scene_width * 0.4 + scene_width * 0.5, y * scene_height * 0.4 + scene_height * 0.5
        
            # Choose node color based on state
            if current_node and node == current_node:
                brush = QBrush(QColor(255, 255, 0))  # Yellow for current node
                pen = QPen(QColor(0, 0, 0), 2)
            elif path and node in [n for edge in path for n in edge]:
                brush = QBrush(QColor(255, 0, 0))  # Red for path nodes
                pen = QPen(QColor(0, 0, 0), 2)
            else:
                brush = QBrush(QColor(70, 130, 180))  # Steel blue for normal nodes
                pen = QPen(QColor(0, 0, 0), 1)
            
            # Adjust node size based on graph size
            node_size = 20 if len(self.graph.nodes()) <= 50 else 15
            ellipse = self.graph_scene.addEllipse(x-node_size/2, y-node_size/2, node_size, node_size, pen, brush)
            
            # Add node label (only for smaller graphs or important nodes)
            if len(self.graph.nodes()) <= 50 or current_node == node or (path and node in [n for edge in path for n in edge]):
                text = self.graph_scene.addText(str(node))
                text.setDefaultTextColor(QColor(0, 0, 0))
                text.setPos(x-15, y-30)

    def execute_algorithm(self):
        if not self.graph:
            QMessageBox.warning(self, "Error", "Please load a graph first")
            return
            
        from_node = self.from_combo.currentText()
        to_node = self.to_combo.currentText()
        
        if from_node == to_node:
            QMessageBox.warning(self, "Error", "Start and end nodes must be different")
            return
            
        algorithm = self.algo_combo.currentText()
        
        try:
            if algorithm == "Dijkstra":
                path, distance, steps = self.run_dijkstra(from_node, to_node)
            else:
                path, distance, steps = self.run_bellman_ford(from_node, to_node)
            
            self.visualize_algorithm_steps(steps, path, distance)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Algorithm failed: {str(e)}")
    
    def run_dijkstra(self, start, end):
        # Dijkstra implementation with step tracking
        distances = {node: float('inf') for node in self.graph.nodes()}
        distances[start] = 0
        previous = {}
        pq = [(0, start)]
        
        steps = []  # Store each step for visualization
        
        while pq:
            current_dist, current_node = heapq.heappop(pq)
            steps.append(('visit', current_node, dict(distances)))
            
            if current_node == end:
                break
                
            if current_dist > distances[current_node]:
                continue
                
            for neighbor, attrs in self.graph[current_node].items():
                distance = current_dist + attrs['weight']
                if distance < distances[neighbor]:
                    distances[neighbor] = distance
                    previous[neighbor] = current_node
                    heapq.heappush(pq, (distance, neighbor))
                    steps.append(('update', neighbor, dict(distances)))
        
        # Reconstruct path
        path = []
        if end in previous or start == end:
            current = end
            while current in previous:
                path.append((previous[current], current))
                current = previous[current]
            path.reverse()
        
        return path, distances.get(end, float('inf')), steps

    def run_bellman_ford(self, start, end):
        # Bellman-Ford implementation with step tracking
        distances = {node: float('inf') for node in self.graph.nodes()}
        distances[start] = 0
        previous = {}
        
        steps = []
        steps.append(('init', start, dict(distances)))
        
        # Relax edges |V| - 1 times
        for i in range(len(self.graph.nodes()) - 1):
            updated = False
            for u, v, attrs in self.graph.edges(data=True):
                weight = attrs['weight']
                if distances[u] != float('inf') and distances[u] + weight < distances[v]:
                    distances[v] = distances[u] + weight
                    previous[v] = u
                    updated = True
                    steps.append(('update', f"{u}->{v}", dict(distances)))
            
            if not updated:
                break
        
        # Reconstruct path
        path = []
        if end in previous or start == end:
            current = end
            while current in previous:
                path.append((previous[current], current))
                current = previous[current]
            path.reverse()
        
        return path, distances.get(end, float('inf')), steps

    def visualize_algorithm_steps(self, steps, final_path, total_distance):
        self.current_step = 0
        self.steps = steps
        self.final_path = final_path
        self.total_distance = total_distance
        
        # Stop any existing timer
        if self.animation_timer and self.animation_timer.isActive():
            self.animation_timer.stop()
        
        # Create animation timer with adjustable speed
        speed = self.speed_slider.value()
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self.next_step)
        self.animation_timer.start(speed)

    def next_step(self):
        if self.current_step < len(self.steps):
            step_type, node, distances = self.steps[self.current_step]
            
            # Update display
            current_node = node if step_type == 'visit' else None
            self.draw_graph(current_node=current_node)
            self.update_results_text(step_type, node, distances)
            self.current_step += 1
        else:
            # Show final path
            self.animation_timer.stop()
            self.draw_graph(path=self.final_path)
            self.show_final_results()
    
    def update_results_text(self, step_type, node, distances):
        text = f"Step {self.current_step + 1}/{len(self.steps)}:\n"
        if step_type == 'visit':
            text += f"📍 Visiting node: {node}\n"
        elif step_type == 'update':
            text += f"🔄 Updating distances via: {node}\n"
        elif step_type == 'init':
            text += f"🚀 Initializing algorithm from node: {node}\n"
        
        # Show only relevant distances (non-infinity or recently changed)
        text += "Current distances:\n"
        relevant_nodes = []
        for n, dist in distances.items():
            if dist != float('inf') or n == node:
                relevant_nodes.append((n, dist))
        
        # Sort by distance
        relevant_nodes.sort(key=lambda x: x[1])
        
        for node, dist in relevant_nodes[:10]:  # Show top 10 closest nodes
            if dist == float('inf'):
                text += f"  {node}: ∞\n"
            else:
                text += f"  {node}: {dist:.2f}\n"
        
        if len(relevant_nodes) > 10:
            text += f"  ... and {len(relevant_nodes) - 10} more nodes\n"
        
        self.results_text.setText(text)

    def show_final_results(self):
        text = f"🎉 Shortest Path Found!\n"
        text += f"📏 Total Distance: {self.total_distance:.2f}\n"
        if self.final_path:
            path_nodes = [self.final_path[0][0]] + [edge[1] for edge in self.final_path]
            text += f"🛣️  Path: {' → '.join(map(str, path_nodes))}"
        else:
            text += "❌ No path found between selected nodes!"
        self.results_text.setText(text)

    def reset_visualization(self):
        if self.animation_timer and self.animation_timer.isActive():
            self.animation_timer.stop()
        self.draw_graph()
        self.results_text.clear()
        self.current_step = 0
        self.steps = []
        self.final_path = []

def main():
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Set dark theme for better visualization
    app.setStyleSheet("""
        QMainWindow {
            background-color: #2b2b2b;
            color: #ffffff;
        }
        QGroupBox {
            color: #ffffff;
            font-weight: bold;
            border: 1px solid #555;
            border-radius: 5px;
            margin-top: 1ex;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px 0 5px;
        }
        QTextEdit {
            background-color: #1e1e1e;
            color: #ffffff;
            border: 1px solid #555;
        }
    """)
    
    visualizer = SPPVisualizer()
    visualizer.show()
    
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()