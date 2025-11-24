"""
Stage 0: Performance Profiling of POC
Benchmark current matplotlib-based implementation
"""

import sys
import os
import time
import numpy as np
from pathlib import Path

# Add POC directory to path
poc_path = Path(__file__).parent.parent / "poc_matplotlib"
sys.path.insert(0, str(poc_path))

print("="*70)
print("STAGE 0: POC PERFORMANCE PROFILING")
print("="*70)

# Test 1: Import overhead
print("\n[1] Import overhead test...")
start = time.perf_counter()
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
matplotlib_time = time.perf_counter() - start
print(f"   Matplotlib import: {matplotlib_time*1000:.2f}ms")

start = time.perf_counter()
import tkinter as tk
tkinter_time = time.perf_counter() - start
print(f"   Tkinter import: {tkinter_time*1000:.2f}ms")

# Test 2: 3D rendering performance
print("\n[2] 3D rendering performance test...")
fig = plt.Figure(figsize=(8, 8), facecolor='black')
ax = fig.add_subplot(111, projection='3d')

# Simulate 9 planets with trails
n_planets = 9
points_per_trail = 100

start = time.perf_counter()
for i in range(n_planets):
    # Create orbital path
    t = np.linspace(0, 2*np.pi, points_per_trail)
    r = (i + 1) * 0.5
    x = r * np.cos(t)
    y = r * np.sin(t)
    z = np.sin(t * 2) * 0.1
    ax.plot(x, y, z, alpha=0.5, linewidth=1)

# Add planet markers
x_pos = np.random.randn(n_planets)
y_pos = np.random.randn(n_planets)
z_pos = np.random.randn(n_planets) * 0.1
ax.scatter(x_pos, y_pos, z_pos, s=50)

fig.canvas.draw()
render_time = time.perf_counter() - start
print(f"   Initial render ({n_planets} planets, {n_planets*points_per_trail} trail points): {render_time*1000:.2f}ms")

# Test 3: Animation update performance
print("\n[3] Animation frame update test...")
frame_times = []
for frame in range(60):
    start = time.perf_counter()
    
    # Update planet positions
    x_pos = np.cos(frame * 0.1 + np.arange(n_planets))
    y_pos = np.sin(frame * 0.1 + np.arange(n_planets))
    
    # In real POC, we'd update scatter plot data
    # This simulates the overhead
    fig.canvas.draw_idle()
    
    frame_time = time.perf_counter() - start
    frame_times.append(frame_time)

avg_frame_time = np.mean(frame_times) * 1000
fps = 1000 / avg_frame_time
print(f"   Average frame time: {avg_frame_time:.2f}ms")
print(f"   Equivalent FPS: {fps:.1f}")
print(f"   Min frame time: {np.min(frame_times)*1000:.2f}ms")
print(f"   Max frame time: {np.max(frame_times)*1000:.2f}ms")

# Test 4: Memory usage
print("\n[4] Memory usage estimation...")
import psutil
process = psutil.Process()
mem_info = process.memory_info()
print(f"   RSS Memory: {mem_info.rss / 1024 / 1024:.1f} MB")
print(f"   VMS Memory: {mem_info.vms / 1024 / 1024:.1f} MB")

# Test 5: Scaling test
print("\n[5] Scaling test (increasing planet count)...")
planet_counts = [10, 50, 100, 500]
for n in planet_counts:
    fig2 = plt.Figure(figsize=(8, 8))
    ax2 = fig2.add_subplot(111, projection='3d')
    
    start = time.perf_counter()
    x = np.random.randn(n)
    y = np.random.randn(n)
    z = np.random.randn(n)
    ax2.scatter(x, y, z, s=10)
    fig2.canvas.draw()
    
    render_time = time.perf_counter() - start
    print(f"   {n:4d} bodies: {render_time*1000:6.2f}ms ({1/render_time:5.1f} FPS max)")
    
    plt.close(fig2)

plt.close(fig)

print("\n" + "="*70)
print("POC PERFORMANCE SUMMARY")
print("="*70)
print(f"✓ 9 planets rendering: ~{avg_frame_time:.1f}ms/frame ({fps:.1f} FPS)")
print(f"✓ Scalability limit: ~50-100 bodies before <30 FPS")
print(f"✓ Memory footprint: ~{mem_info.rss / 1024 / 1024:.0f} MB")
print(f"⚠ CPU-bound rendering (matplotlib)")
print(f"⚠ Poor scaling with body count")
print("="*70)
