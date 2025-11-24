import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.animation import FuncAnimation
import numpy as np
from astroquery.jplhorizons import Horizons
from pythonosc import udp_client
from astropy.time import Time
import threading
import time

class OrbitApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Solar System Orbit Visualizer & Sonifier")
        self.root.geometry("1200x800")
        
        # --- OSC Configuration ---
        self.osc_ip = "127.0.0.1"
        self.osc_port = 5005
        self.client = udp_client.SimpleUDPClient(self.osc_ip, self.osc_port)
        self.is_sending = False

        # --- UI Layout ---
        control_frame = tk.Frame(root, bg="#2c3e50")
        control_frame.pack(side=tk.LEFT, fill=tk.Y, ipadx=10)

        # Title
        tk.Label(control_frame, text="Orbital Controls", font=("Arial", 16, "bold"), bg="#2c3e50", fg="white").pack(pady=20)

        # Planet Selection
        tk.Label(control_frame, text="Select Target Body:", bg="#2c3e50", fg="white").pack(pady=5)
        self.bodies = {
            "Mercury": 199,
            "Venus": 299,
            "Earth": 399,
            "Mars": 499,
            "Jupiter": 599,
            "Saturn": 699,
            "Uranus": 799,
            "Neptune": 899,
            "Pluto": 999
        }
        self.selected_body = tk.StringVar(value="Earth")
        self.combo = ttk.Combobox(control_frame, textvariable=self.selected_body, values=list(self.bodies.keys()))
        self.combo.pack(pady=5)
        self.combo.bind("<<ComboboxSelected>>", self.on_planet_change)

        # Status Label
        self.status_label = tk.Label(control_frame, text="Status: Ready", bg="#2c3e50", fg="#ecf0f1", wraplength=180)
        self.status_label.pack(pady=20)

        # OSC Controls
        tk.Label(control_frame, text="OSC Transmission", font=("Arial", 12, "bold"), bg="#2c3e50", fg="white").pack(pady=(20, 5))
        self.btn_toggle_osc = tk.Button(control_frame, text="Start Sonification Stream", command=self.toggle_osc, bg="#e74c3c", fg="white", width=20)
        self.btn_toggle_osc.pack(pady=10)
        
        tk.Label(control_frame, text=f"Target: {self.osc_ip}:{self.osc_port}", font=("Arial", 8), bg="#2c3e50", fg="#bdc3c7").pack(pady=5)

        # --- Matplotlib Visualization ---
        self.fig = plt.Figure(figsize=(8, 8), dpi=100, facecolor='black')
        self.ax = self.fig.add_subplot(111, projection='3d')
        self.setup_plot_style()

        self.canvas = FigureCanvasTkAgg(self.fig, master=root)
        self.canvas.get_tk_widget().pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # --- Data Containers ---
        self.all_orbits = {}  # Store orbit data for all planets
        self.selected_vectors = None  # Current selected planet's vectors
        self.orbit_lines = {}  # Plot objects for each orbit
        self.planet_points = {}  # Plot objects for each planet marker
        self.planet_indices = {}  # Track current position index for each planet
        self.orbital_periods = {  # Approximate orbital periods in Earth days
            "Mercury": 88, "Venus": 225, "Earth": 365, "Mars": 687,
            "Jupiter": 4333, "Saturn": 10759, "Uranus": 30687, "Neptune": 60190, "Pluto": 90560
        }
        
        # Orbit info text
        self.orbit_info_text = None
        
        # Start initial load of all orbits
        self.load_all_orbits()

    def setup_plot_style(self):
        """Configures the plot to look like space."""
        self.ax.set_facecolor('black')
        self.ax.grid(False)
        self.ax.xaxis.pane.fill = False
        self.ax.yaxis.pane.fill = False
        self.ax.zaxis.pane.fill = False
        self.ax.xaxis.pane.set_edgecolor('black')
        self.ax.yaxis.pane.set_edgecolor('black')
        self.ax.zaxis.pane.set_edgecolor('black')
        self.ax.set_axis_off()
        
        # Plot the Sun
        self.ax.scatter([0], [0], [0], color='yellow', s=200, label='Sun', marker='o', edgecolors='orange')

    def toggle_osc(self):
        if self.is_sending:
            self.is_sending = False
            self.btn_toggle_osc.config(text="Start Sonification Stream", bg="#e74c3c")
            self.status_label.config(text="OSC Stream Stopped")
        else:
            if self.selected_vectors is None:
                messagebox.showwarning("No Data", "Please wait for orbital data to load.")
                return
            self.is_sending = True
            self.btn_toggle_osc.config(text="Stop Sonification Stream", bg="#27ae60")
            threading.Thread(target=self.osc_loop, daemon=True).start()

    def osc_loop(self):
        """Threaded loop to send data over OSC."""
        while self.is_sending and self.selected_vectors is not None:
            try:
                # Get current frame data based on planet's animation position
                planet_name = self.selected_body.get()
                if planet_name in self.planet_indices:
                    idx = int(self.planet_indices[planet_name]) % len(self.selected_vectors)
                else:
                    idx = 0
                
                row = self.selected_vectors[idx]
                
                # Data to send
                x, y, z = row['x'], row['y'], row['z']
                vx, vy, vz = row['vx'], row['vy'], row['vz']
                r = row['range'] # Distance from sun
                
                # Send OSC Bundle
                planet_name = self.selected_body.get()
                self.client.send_message(f"/orbit/{planet_name}/pos", [float(x), float(y), float(z)])
                self.client.send_message(f"/orbit/{planet_name}/vel", [float(vx), float(vy), float(vz)])
                self.client.send_message(f"/orbit/{planet_name}/dist", float(r))
                
                self.root.after(0, lambda: self.status_label.config(text=f"Sending OSC: {planet_name}\nDist: {r:.2f} AU"))
                
                # Sleep to simulate data rate (approx 30fps data stream)
                time.sleep(0.05)
                
            except Exception as e:
                print(f"OSC Error: {e}")
                self.is_sending = False

    def on_planet_change(self, event):
        planet_name = self.selected_body.get()
        if planet_name in self.all_orbits:
            self.selected_vectors = self.all_orbits[planet_name]
            self.update_plot_highlight()
            self.status_label.config(text=f"Selected: {planet_name}")
        else:
            self.status_label.config(text=f"Loading {planet_name}...")

    def load_all_orbits(self):
        """Load complete orbital data for all planets."""
        def fetch_orbits():
            now = Time.now()
            start_time = now.iso
            
            for planet_name, body_id in self.bodies.items():
                try:
                    # Get full orbital period for each planet
                    period_days = self.orbital_periods[planet_name]
                    end_time = (now + period_days).iso
                    
                    print(f"Loading {planet_name} orbit (period: {period_days} days)...")
                    obj = Horizons(id=body_id, location='@sun', 
                                 epochs={'start': start_time, 'stop': end_time, 'step': '5d'})
                    vectors = obj.vectors()
                    self.all_orbits[planet_name] = vectors
                    print(f"✓ {planet_name}: {len(vectors)} points loaded")
                    
                except Exception as e:
                    error_msg = self._safe_error_msg(e)
                    print(f"✗ Error loading {planet_name}: {error_msg}")
            
            # Set initial selection
            selected = self.selected_body.get()
            if selected in self.all_orbits:
                self.selected_vectors = self.all_orbits[selected]
            
            # Update plot on main thread
            self.root.after(0, self.update_plot)
        
        self.status_label.config(text="Loading all orbits...")
        threading.Thread(target=fetch_orbits, daemon=True).start()
    
    def _safe_error_msg(self, e):
        """Safely convert exception to string."""
        try:
            return str(e)
        except Exception:
            try:
                return repr(e)
            except Exception:
                return f"{type(e).__name__} error occurred"

    def update_plot(self):
        """Draw all orbits at once."""
        self.ax.clear()
        self.setup_plot_style()
        
        if not self.all_orbits:
            return
        
        # Define planet colors
        planet_colors = {
            "Mercury": "#8C7853", "Venus": "#FFC649", "Earth": "#4A90E2",
            "Mars": "#E27B58", "Jupiter": "#C88B3A", "Saturn": "#FAD5A5",
            "Uranus": "#4FD0E8", "Neptune": "#4166F5", "Pluto": "#A88372"
        }
        
        selected = self.selected_body.get()
        
        # Plot all orbits
        for planet_name, vectors in self.all_orbits.items():
            x, y, z = vectors['x'], vectors['y'], vectors['z']
            color = planet_colors.get(planet_name, 'gray')
            
            if planet_name == selected:
                # Highlight selected planet
                line, = self.ax.plot(x, y, z, color=color, alpha=0.9, linewidth=2.5, label=planet_name)
                self.orbit_lines[planet_name] = line
                # Add planet marker
                point, = self.ax.plot([x[0]], [y[0]], [z[0]], 'o', color=color, 
                                     markersize=10, markeredgecolor='white', markeredgewidth=1.5)
                self.planet_points[planet_name] = point
            else:
                # Dim other orbits
                line, = self.ax.plot(x, y, z, color=color, alpha=0.3, linewidth=1)
                self.orbit_lines[planet_name] = line
                # Small markers for other planets
                point, = self.ax.plot([x[0]], [y[0]], [z[0]], 'o', color=color, 
                                     markersize=4, alpha=0.5)
                self.planet_points[planet_name] = point
        
        # Add orbit statistics for selected planet
        if selected in self.all_orbits:
            self.add_orbit_stats(selected)
        
        # Set view limits based on Neptune's orbit (largest)
        if "Neptune" in self.all_orbits:
            x = self.all_orbits["Neptune"][:]['x']
            y = self.all_orbits["Neptune"][:]['y']
            z = self.all_orbits["Neptune"][:]['z']
            max_range = max(x.max()-x.min(), y.max()-y.min(), z.max()-z.min()) / 2.0
            self.ax.set_xlim(-max_range*1.1, max_range*1.1)
            self.ax.set_ylim(-max_range*1.1, max_range*1.1)
            self.ax.set_zlim(-max_range*0.3, max_range*0.3)
        
        self.status_label.config(text=f"All orbits loaded")
        self.canvas.draw()
        
        # Start animation
        self.animate()

    def add_orbit_stats(self, planet_name):
        """Add orbital statistics text to the plot."""
        vectors = self.all_orbits[planet_name]
        
        # Calculate statistics
        distances = vectors['range']
        velocities = np.sqrt(vectors['vx']**2 + vectors['vy']**2 + vectors['vz']**2)
        
        perihelion = distances.min()
        aphelion = distances.max()
        avg_dist = distances.mean()
        avg_vel = velocities.mean()
        period = self.orbital_periods[planet_name]
        
        stats_text = f"{planet_name} Orbital Data:\n"
        stats_text += f"Period: {period:.0f} days ({period/365.25:.1f} years)\n"
        stats_text += f"Avg Distance: {avg_dist:.2f} AU\n"
        stats_text += f"Perihelion: {perihelion:.2f} AU\n"
        stats_text += f"Aphelion: {aphelion:.2f} AU\n"
        stats_text += f"Avg Velocity: {avg_vel:.2f} AU/day"
        
        # Remove old text if exists
        if self.orbit_info_text:
            self.orbit_info_text.remove()
        
        # Add text to plot
        self.orbit_info_text = self.ax.text2D(0.02, 0.98, stats_text,
                                              transform=self.ax.transAxes,
                                              fontsize=10, verticalalignment='top',
                                              bbox=dict(boxstyle='round', facecolor='black', alpha=0.7),
                                              color='white', family='monospace')
    
    def update_plot_highlight(self):
        """Update plot to highlight newly selected planet."""
        if not self.all_orbits:
            return
        
        selected = self.selected_body.get()
        planet_colors = {
            "Mercury": "#8C7853", "Venus": "#FFC649", "Earth": "#4A90E2",
            "Mars": "#E27B58", "Jupiter": "#C88B3A", "Saturn": "#FAD5A5",
            "Uranus": "#4FD0E8", "Neptune": "#4166F5", "Pluto": "#A88372"
        }
        
        # Update line styles
        for planet_name, line in self.orbit_lines.items():
            color = planet_colors.get(planet_name, 'gray')
            if planet_name == selected:
                line.set_alpha(0.9)
                line.set_linewidth(2.5)
            else:
                line.set_alpha(0.3)
                line.set_linewidth(1)
        
        # Update markers
        for planet_name, point in self.planet_points.items():
            if planet_name == selected:
                point.set_markersize(10)
                point.set_markeredgewidth(1.5)
                point.set_markeredgecolor('white')
                point.set_alpha(1.0)
            else:
                point.set_markersize(4)
                point.set_markeredgewidth(0)
                point.set_alpha(0.5)
        
        # Update stats
        self.add_orbit_stats(selected)
        self.canvas.draw()
    
    def animate(self):
        """Animate planet positions along their orbits."""
        if self.all_orbits:
            # Update each planet's position independently
            for planet_name, vectors in self.all_orbits.items():
                if planet_name in self.planet_points:
                    # Initialize index if not exists
                    if planet_name not in self.planet_indices:
                        self.planet_indices[planet_name] = 0
                    
                    # Calculate speed based on orbital period relative to fastest (Mercury)
                    # Faster planets increment more per frame
                    fastest_period = self.orbital_periods["Mercury"]
                    period_ratio = fastest_period / self.orbital_periods[planet_name]
                    
                    # Increment with fractional step for smooth motion
                    self.planet_indices[planet_name] += period_ratio
                    
                    # Get current index (wraps around smoothly)
                    idx = int(self.planet_indices[planet_name]) % len(vectors)
                    
                    x = vectors['x'][idx]
                    y = vectors['y'][idx]
                    z = vectors['z'][idx]
                    
                    self.planet_points[planet_name].set_data([x], [y])
                    self.planet_points[planet_name].set_3d_properties([z])
            
            self.canvas.draw_idle()
        
        # Schedule next frame
        self.root.after(50, self.animate)

if __name__ == "__main__":
    root = tk.Tk()
    app = OrbitApp(root)
    root.mainloop()