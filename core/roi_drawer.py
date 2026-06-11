"""Interactive ROI drawer with area input during drawing."""

import cv2
import numpy as np
import tkinter as tk
from tkinter import messagebox, simpledialog
from typing import List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class Polygon:
    """Represents a polygon zone with area."""
    points: List[Tuple[int, int]]
    zone_id: int
    zone_name: str
    real_area_m2: float
    color: Tuple[int, int, int] = (0, 255, 255)


class ZoneAreaDialog:
    """Simple dialog for zone name and area input."""
    
    def __init__(self, zone_id: int, point_count: int):
        """Initialize dialog."""
        self.zone_id = zone_id
        self.point_count = point_count
        self.result = None
        
        self.root = tk.Tk()
        self.root.title(f"Configure Zone {zone_id}")
        self.root.geometry("600x550")
        self.root.resizable(False, False)
        
        # Bring window to front and center
        self.root.lift()
        self.root.attributes('-topmost', True)
        self.root.after_idle(self.root.attributes, '-topmost', False)
        
        # Center on screen
        self.root.update_idletasks()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - 600) // 2
        y = (screen_height - 550) // 2
        self.root.geometry(f"600x550+{x}+{y}")
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Create dialog widgets."""
        # Header
        header = tk.Frame(self.root, bg='#2c3e50', height=80)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header, text=f"Zone {self.zone_id} Configuration",
                font=('Arial', 18, 'bold'), bg='#2c3e50', fg='white').pack(pady=20)
        
        # Content
        content = tk.Frame(self.root, padx=30, pady=25)
        content.pack(fill='both', expand=True)
        
        # Info
        info = tk.Label(content, text=f"Polygon with {self.point_count} points drawn",
                       font=('Arial', 10), fg='gray')
        info.pack(pady=(0, 20))
        
        # Zone name
        tk.Label(content, text="Zone Name:", font=('Arial', 12, 'bold')).pack(anchor='w', pady=(0, 5))
        self.name_var = tk.StringVar(value=f"Zone {self.zone_id}")
        name_entry = tk.Entry(content, textvariable=self.name_var, font=('Arial', 12), width=40)
        name_entry.pack(fill='x', pady=(0, 20))
        
        # Area input
        tk.Label(content, text="Real-World Area (m²):", font=('Arial', 12, 'bold')).pack(anchor='w', pady=(0, 5))
        
        area_frame = tk.Frame(content)
        area_frame.pack(fill='x', pady=(0, 10))
        
        self.area_var = tk.StringVar(value="100.0")
        area_entry = tk.Entry(area_frame, textvariable=self.area_var, font=('Arial', 14, 'bold'), width=20)
        area_entry.pack(side='left', padx=(0, 10))
        tk.Label(area_frame, text="m²", font=('Arial', 14, 'bold'), fg='#3498db').pack(side='left')
        
        tk.Label(content, text="⚠ Enter the actual floor area that this zone covers",
                font=('Arial', 9), fg='#e67e22').pack(anchor='w', pady=(5, 20))
        
        # Preview
        preview_frame = tk.Frame(content, bg='#ecf0f1', relief='solid', borderwidth=2)
        preview_frame.pack(fill='x', pady=(0, 20))
        
        self.preview_label = tk.Label(preview_frame, text="",
                                      font=('Arial', 10, 'bold'), bg='#ecf0f1', justify='left')
        self.preview_label.pack(padx=15, pady=15)
        
        self.area_var.trace('w', self._update_preview)
        self._update_preview()
        
        # Instructions
        instruction = tk.Label(content, 
                              text="💡 Fill in the zone name and area above, then click the green button",
                              font=('Arial', 10, 'italic'), fg='#3498db', wraplength=550)
        instruction.pack(pady=(0, 20))
        
        # Buttons - EXTRA LARGE
        button_frame = tk.Frame(content)
        button_frame.pack(fill='x', pady=(10, 0))
        
        # Big green save button - VERY PROMINENT
        save_btn = tk.Button(button_frame, 
                            text="✓  SAVE ZONE & CONTINUE  ✓", 
                            command=self._save,
                            bg='#27ae60', 
                            fg='white', 
                            font=('Arial', 14, 'bold'),
                            padx=40, 
                            pady=20, 
                            cursor='hand2', 
                            relief='raised', 
                            bd=5,
                            activebackground='#229954')
        save_btn.pack(fill='x', pady=(0, 15))
        
        # Smaller cancel button
        cancel_btn = tk.Button(button_frame, 
                              text="✗ Discard Zone", 
                              command=self._cancel,
                              bg='#95a5a6', 
                              fg='white', 
                              font=('Arial', 10),
                              padx=20, 
                              pady=10,
                              cursor='hand2')
        cancel_btn.pack(fill='x')
        
        # Bind Enter key to save
        self.root.bind('<Return>', lambda e: self._save())
    
    def _update_preview(self, *args):
        """Update capacity preview."""
        try:
            area = float(self.area_var.get())
            if area > 0:
                safe_count = int(0.5 * area)
                critical_count = int(2.0 * area)
                
                text = f"Safe capacity: ~{safe_count} people\nDanger threshold: >{critical_count} people"
                self.preview_label.config(text=text, fg='#27ae60')
            else:
                self.preview_label.config(text="Area must be > 0", fg='#e74c3c')
        except:
            self.preview_label.config(text="Enter valid area", fg='#95a5a6')
    
    def _save(self):
        """Save configuration."""
        try:
            area = float(self.area_var.get())
            if area <= 0:
                messagebox.showerror("Error", "Area must be greater than 0")
                return
            
            name = self.name_var.get().strip()
            if not name:
                messagebox.showerror("Error", "Please enter a zone name")
                return
            
            self.result = (name, area)
            self.root.quit()
            self.root.destroy()
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid number for area")
    
    def _cancel(self):
        """Cancel configuration."""
        self.result = None
        self.root.quit()
        self.root.destroy()
    
    def show(self):
        """Show dialog and return result."""
        self.root.mainloop()
        return self.result


class ROIDrawer:
    """
    Interactive polygon drawer with immediate area configuration.
    
    Workflow:
    1. User draws polygon points
    2. Press 'c' to complete
    3. Immediately opens dialog to enter name and area
    4. Returns to drawing next zone
    """
    
    def __init__(self, frame: np.ndarray, max_zones: int = 10):
        """Initialize ROI drawer."""
        # Get screen dimensions
        import tkinter as tk
        root = tk.Tk()
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        root.destroy()
        
        # Calculate scaling to fit 80% of screen
        max_width = int(screen_width * 0.8)
        max_height = int(screen_height * 0.8)
        
        frame_height, frame_width = frame.shape[:2]
        
        # Calculate scale factor
        width_scale = max_width / frame_width
        height_scale = max_height / frame_height
        self.scale_factor = min(width_scale, height_scale, 1.0)  # Don't upscale
        
        # Resize frame if needed
        if self.scale_factor < 1.0:
            new_width = int(frame_width * self.scale_factor)
            new_height = int(frame_height * self.scale_factor)
            self.base_frame = cv2.resize(frame, (new_width, new_height))
            self.original_frame = frame
            print(f"📏 Frame scaled: {frame_width}x{frame_height} → {new_width}x{new_height} (scale: {self.scale_factor:.2f})")
        else:
            self.base_frame = frame.copy()
            self.original_frame = frame
            print(f"📏 Frame size: {frame_width}x{frame_height} (no scaling needed)")
        
        self.display_frame = self.base_frame.copy()
        self.max_zones = max_zones
        
        self.completed_polygons: List[Polygon] = []
        self.current_points: List[Tuple[int, int]] = []
        self.window_name = "Draw Zones | Left-click=Add point | 'c'=Complete | 'r'=Reset | 'q'=Finish"
        
        self.colors = [
            (0, 255, 255), (255, 0, 255), (255, 255, 0), (0, 165, 255),
            (203, 192, 255), (0, 255, 0), (255, 0, 0), (0, 128, 255),
            (147, 20, 255), (0, 255, 127)
        ]
    
    def mouse_callback(self, event: int, x: int, y: int, flags: int, param):
        """Handle mouse events."""
        if event == cv2.EVENT_LBUTTONDOWN:
            self.current_points.append((x, y))
            self._update_display()
            
        elif event == cv2.EVENT_MOUSEMOVE and len(self.current_points) > 0:
            temp_frame = self.display_frame.copy()
            cv2.line(temp_frame, self.current_points[-1], (x, y), (255, 255, 255), 1)
            cv2.imshow(self.window_name, temp_frame)
    
    def _update_display(self):
        """Update display with polygons."""
        self.display_frame = self.base_frame.copy()
        
        # Draw completed polygons (scale if needed)
        for poly in self.completed_polygons:
            # Scale polygon points for display
            if self.scale_factor < 1.0:
                display_points = [(int(x * self.scale_factor), int(y * self.scale_factor)) 
                                for x, y in poly.points]
            else:
                display_points = poly.points
            
            pts = np.array(display_points, dtype=np.int32)
            cv2.polylines(self.display_frame, [pts], True, poly.color, 2)
            
            overlay = self.display_frame.copy()
            cv2.fillPoly(overlay, [pts], poly.color)
            cv2.addWeighted(overlay, 0.2, self.display_frame, 0.8, 0, self.display_frame)
            
            # Label
            cx = int(np.mean([p[0] for p in display_points]))
            cy = int(np.mean([p[1] for p in display_points]))
            
            label = f"{poly.zone_name}"
            label2 = f"{poly.real_area_m2:.0f}m²"
            
            cv2.putText(self.display_frame, label, (cx - 40, cy - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(self.display_frame, label2, (cx - 30, cy + 15),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Draw current polygon
        if len(self.current_points) > 0:
            zone_id = len(self.completed_polygons) + 1
            color = self.colors[zone_id % len(self.colors)]
            
            for point in self.current_points:
                cv2.circle(self.display_frame, point, 5, color, -1)
            
            if len(self.current_points) > 1:
                pts = np.array(self.current_points, dtype=np.int32)
                cv2.polylines(self.display_frame, [pts], False, color, 2)
            
            if len(self.current_points) >= 3:
                cv2.line(self.display_frame, self.current_points[-1],
                        self.current_points[0], (200, 200, 200), 1)
        
        # Instructions
        instructions = [
            f"Drawing Zone {len(self.completed_polygons) + 1}/{self.max_zones} | Points: {len(self.current_points)}",
            "'c'=Complete (min 3 pts) | 'r'=Reset | 'u'=Undo | 'q'=Finish"
        ]
        
        for i, text in enumerate(instructions):
            y = 30 + i * 30
            cv2.rectangle(self.display_frame, (5, y - 20), (len(text) * 10 + 10, y + 5), (0, 0, 0), -1)
            cv2.putText(self.display_frame, text, (10, y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        cv2.imshow(self.window_name, self.display_frame)
    
    def _configure_zone(self, zone_id: int, points: List[Tuple[int, int]]) -> Optional[Tuple[str, float]]:
        """Show configuration dialog for zone."""
        dialog = ZoneAreaDialog(zone_id, len(points))
        return dialog.show()
    
    def _complete_current_polygon(self):
        """Complete current polygon with immediate configuration."""
        if len(self.current_points) < 3:
            print("⚠ Need at least 3 points")
            return
        
        zone_id = len(self.completed_polygons) + 1
        color = self.colors[zone_id % len(self.colors)]
        
        print(f"\n📝 Opening configuration for Zone {zone_id}...")
        
        # Scale points back to original coordinates if needed
        if self.scale_factor < 1.0:
            original_points = [(int(x / self.scale_factor), int(y / self.scale_factor)) 
                             for x, y in self.current_points]
        else:
            original_points = self.current_points.copy()
        
        # Get zone configuration
        config = self._configure_zone(zone_id, self.current_points)
        
        if config:
            name, area = config
            
            polygon = Polygon(
                points=original_points,  # Save original coordinates
                zone_id=zone_id,
                zone_name=name,
                real_area_m2=area,
                color=color
            )
            
            self.completed_polygons.append(polygon)
            print(f"✅ Zone {zone_id} saved: '{name}' ({area}m²) with {len(original_points)} points")
            print(f"   Safe capacity: ~{int(0.5 * area)} people")
            print(f"   {len(self.completed_polygons)}/{self.max_zones} zones completed")
            
            if len(self.completed_polygons) < self.max_zones:
                print(f"\n🎨 Ready to draw Zone {len(self.completed_polygons) + 1}")
                print("   → Click to add points, then press 'c' to complete")
            
            self.current_points = []
            self._update_display()
        else:
            print(f"❌ Zone {zone_id} discarded - polygon not saved")
            self.current_points = []
            self._update_display()
    
    def draw_zones(self) -> List[Polygon]:
        """Start zone drawing interface."""
        # Create resizable window
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(self.window_name, self.mouse_callback)
        
        # Get screen size and resize frame to fit
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        root.destroy()
        
        # Calculate appropriate window size (80% of screen)
        target_width = int(screen_width * 0.8)
        target_height = int(screen_height * 0.8)
        
        # Resize frame to fit if needed
        frame_height, frame_width = self.base_frame.shape[:2]
        if frame_width > target_width or frame_height > target_height:
            # Calculate scaling
            width_scale = target_width / frame_width
            height_scale = target_height / frame_height
            scale = min(width_scale, height_scale)
            
            new_width = int(frame_width * scale)
            new_height = int(frame_height * scale)
            
            self.base_frame = cv2.resize(self.base_frame, (new_width, new_height))
            self.display_frame = self.base_frame.copy()
            
            print(f"📺 Window resized to fit screen: {new_width}x{new_height}")
        
        # Set window size
        cv2.resizeWindow(self.window_name, self.base_frame.shape[1], self.base_frame.shape[0])
        
        self._update_display()
        
        print(f"\n{'='*70}")
        print("🎯 ZONE DRAWING MODE")
        print(f"{'='*70}")
        print("1. Left-click to add points to polygon")
        print("2. Press 'c' to complete zone (opens config dialog)")
        print("3. Enter zone name and area in dialog")
        print("4. Continue drawing or press 'q' to finish")
        print(f"{'='*70}\n")
        
        while True:
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('c'):
                self._complete_current_polygon()
                
                if len(self.completed_polygons) >= self.max_zones:
                    print(f"✅ Maximum zones ({self.max_zones}) reached")
                    break
            
            elif key == ord('r'):
                if len(self.current_points) > 0:
                    print(f"🔄 Reset current zone")
                    self.current_points = []
                    self._update_display()
            
            elif key == ord('u'):
                if len(self.current_points) > 0:
                    self.current_points.pop()
                    print(f"↩ Undid last point")
                    self._update_display()
            
            elif key == ord('q') or key == 27:
                if len(self.current_points) >= 3:
                    print("⚠ Current zone has unsaved points. Press 'c' to save or 'r' to discard.")
                else:
                    break
        
        cv2.destroyWindow(self.window_name)
        
        print(f"\n✅ Zone drawing completed: {len(self.completed_polygons)} zones")
        for poly in self.completed_polygons:
            print(f"   • {poly.zone_name}: {poly.real_area_m2}m² ({len(poly.points)} points)")
        
        return self.completed_polygons
