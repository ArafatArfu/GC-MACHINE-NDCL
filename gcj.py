import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
from datetime import datetime
import mysql.connector
import fitz  # PyMuPDF

# --- Configuration Constants ---
CONFIG_FILE = "gc_machine_config.txt"
DB_CONFIG_FILE = "gc_database_config.txt"

# --- Theme Setup (Light Mode) ---
ctk.set_appearance_mode("Light") 
ctk.set_default_color_theme("blue")

# --- Professional Color Palette (Clean Lab Style) ---
COLOR_SIDEBAR      = "#1E293B"   # Dark Slate (Sidebar)
COLOR_SIDEBAR_HOVER= "#334155"   # Lighter Slate
COLOR_BG_MAIN      = "#F1F5F9"   # Cloud Gray (Background)
COLOR_CARD         = "#FFFFFF"   # Pure White (Cards)
COLOR_TEXT_HEAD    = "#0F172A"   # Almost Black (Headers)
COLOR_TEXT_LABEL   = "#64748B"   # Cool Gray (Labels)
COLOR_INPUT_BG     = "#FFFFFF"   # Input Background
COLOR_INPUT_BORDER = "#CBD5E1"   # Input Border
COLOR_ACCENT       = "#2563EB"   # Royal Blue (Action Button)
COLOR_ACCENT_HOVER = "#1D4ED8"   # Darker Blue

class GCRawDataExtractor(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window Setup
        self.title("Gc- ©2026 Metro Solution Ltd")
        self.geometry("1000x720")
        self.minsize(900, 650)
        
        # Grid: Sidebar (Col 0), Main (Col 1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Build UI
        self.setup_sidebar()
        self.setup_main_area()
        
        # Load Defaults
        self.load_config()
        self.log_status("System Ready. Please input Run Parameters.", "INFO")

    # =========================================================================
    #                               USER INTERFACE
    # =========================================================================

    def setup_sidebar(self):
        """Left side navigation bar."""
        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color=COLOR_SIDEBAR)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(4, weight=1)

        # Logo / Title
        ctk.CTkLabel(
            self.sidebar, 
            text="GC ANALYTICS", 
            font=ctk.CTkFont(family="Helvetica", size=22, weight="bold"),
            text_color="#F8FAFC"
        ).grid(row=0, column=0, padx=25, pady=(35, 30), sticky="w")

        # Menu Header
        ctk.CTkLabel(
            self.sidebar, text="CONFIGURATION", 
            text_color="#94A3B8", font=("Helvetica", 11, "bold")
        ).grid(row=1, column=0, padx=25, pady=(0, 10), sticky="w")

        # Sidebar Buttons
        btn_config = {
            "fg_color": "transparent",
            "text_color": "#E2E8F0",
            "hover_color": COLOR_SIDEBAR_HOVER,
            "anchor": "w",
            "height": 45,
            "font": ctk.CTkFont(size=14),
            "corner_radius": 6
        }

        self.btn_db = ctk.CTkButton(self.sidebar, text="  ⚙️   Database Connection", command=self.open_db_config, **btn_config)
        self.btn_db.grid(row=2, column=0, padx=15, pady=5, sticky="ew")

        self.btn_save = ctk.CTkButton(self.sidebar, text="  💾   Save Default Params", command=self.save_config, **btn_config)
        self.btn_save.grid(row=3, column=0, padx=15, pady=5, sticky="ew")

        # Footer
        ctk.CTkLabel(self.sidebar, text="v1.0.2 Stable", text_color="#64748B").grid(row=5, column=0, padx=20, pady=20)

    def setup_main_area(self):
        """Right side main content."""
        self.main_frame = ctk.CTkFrame(self, fg_color=COLOR_BG_MAIN, corner_radius=0)
        self.main_frame.grid(row=0, column=1, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(2, weight=1)

        # Padding container
        self.container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.container.grid(row=0, column=0, sticky="nsew", padx=40, pady=40)
        self.container.grid_columnconfigure(0, weight=1)

        # Header
        ctk.CTkLabel(
            self.container, 
            text="Gc Automation System", 
            font=ctk.CTkFont(family="Arial", size=28, weight="bold"),
            text_color=COLOR_TEXT_HEAD
        ).grid(row=0, column=0, sticky="w", pady=(0, 25))

        # --- Card 1: Run Parameters (Inputs) ---
        self.input_card = ctk.CTkFrame(self.container, fg_color=COLOR_CARD, border_color="#E2E8F0", border_width=1, corner_radius=10)
        self.input_card.grid(row=1, column=0, sticky="ew", pady=(0, 30))
        self.input_card.grid_columnconfigure((0, 1, 2), weight=1) # 3 columns

        # Card Title
        ctk.CTkLabel(
            self.input_card, text="Run Parameters", 
            font=ctk.CTkFont(size=16, weight="bold"), text_color=COLOR_TEXT_HEAD
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=25, pady=(20, 5))

        # Input Fields Setup
        # Format: (Label, VariableName, Row, Col)
        inputs = [
            ("Sample ID", "xsampleid_entry", 1, 0),
            ("Machine Sample Name", "xmachinesample_entry", 1, 1),
            ("Operator / User ID", "xuser_entry", 1, 2),
            ("Test Code", "xcode_entry", 2, 0),
            ("Equipment ID", "xeqpid_entry", 2, 1),
        ]

        for label_txt, var_name, r, c in inputs:
            self.create_input_group(self.input_card, label_txt, var_name, r, c)

        # Action Button (Placed in Row 2, Col 2)
        self.btn_run = ctk.CTkButton(
            self.input_card,
            text="SELECT & EXTRACT",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            text_color="white",
            height=42,
            corner_radius=6,
            command=self.select_pdfs
        )
        self.btn_run.grid(row=2, column=2, padx=20, pady=(28, 25), sticky="ew")

        # --- Card 2: Logs ---
        self.log_frame = ctk.CTkFrame(self.container, fg_color=COLOR_CARD, border_color="#E2E8F0", border_width=1, corner_radius=10)
        self.log_frame.grid(row=2, column=0, sticky="nsew")
        self.log_frame.grid_columnconfigure(0, weight=1)
        self.log_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self.log_frame, text="System Log", 
            font=ctk.CTkFont(size=16, weight="bold"), text_color=COLOR_TEXT_HEAD
        ).grid(row=0, column=0, sticky="w", padx=25, pady=(20, 10))

        self.status_box = ctk.CTkTextbox(
            self.log_frame,
            font=("Consolas", 13),
            fg_color="#F8FAFC",  # Very light gray for text area
            text_color="#334155",
            border_color="#E2E8F0",
            border_width=1,
            corner_radius=6
        )
        self.status_box.grid(row=1, column=0, sticky="nsew", padx=25, pady=(0, 25))
        
        # Color Tags for Text
        self.status_box.tag_config("INFO", foreground="#3B82F6")     # Blue
        self.status_box.tag_config("SUCCESS", foreground="#10B981")  # Green
        self.status_box.tag_config("ERROR", foreground="#EF4444")    # Red

    def create_input_group(self, parent, label_text, var_name, row, col):
        """Helper to create a neat label + entry stack."""
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=col, padx=20, pady=10, sticky="ew")
        
        # Label
        ctk.CTkLabel(
            frame, 
            text=label_text, 
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_TEXT_LABEL,
            anchor="w"
        ).pack(fill="x", pady=(0, 6)) # Spacing between label and entry

        # Entry
        entry = ctk.CTkEntry(
            frame,
            height=40, # Taller height for better text position
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_INPUT_BORDER,
            border_width=1,
            text_color=COLOR_TEXT_HEAD,
            font=("Arial", 14)
        )
        entry.pack(fill="x")
        setattr(self, var_name, entry)

    # =========================================================================
    #                               LOGIC
    # =========================================================================

    # ------------------ Config ------------------
    def save_config(self):
        try:
            with open(CONFIG_FILE, "w") as f:
                f.write(self.xcode_entry.get().strip() + "\n")
                f.write(self.xeqpid_entry.get().strip() + "\n")
            self.log_status("Parameters saved to defaults.", "SUCCESS")
        except Exception as e:
            self.log_status(f"Config save failed: {e}", "ERROR")

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    lines = f.read().splitlines()
                    if len(lines) >= 1:
                        self.xcode_entry.insert(0, lines[0])
                    if len(lines) >= 2:
                        self.xeqpid_entry.insert(0, lines[1])
            except Exception as e:
                self.log_status(f"Config load error: {e}", "ERROR")

    # ------------------ DB Config ------------------
    def open_db_config(self):
        win = ctk.CTkToplevel(self)
        win.title("Database Setup")
        win.geometry("420x550")
        win.transient(self)
        win.grab_set()
        win.configure(fg_color="#FFFFFF") # White popup

        ctk.CTkLabel(win, text="Database Settings", font=("Arial", 20, "bold"), text_color=COLOR_TEXT_HEAD).pack(pady=(25, 5))
        ctk.CTkLabel(win, text="Configure MySQL Connection", text_color="gray").pack(pady=(0, 20))

        entries = {}
        labels = ["Host", "Port", "User", "Password", "Database"]
        
        container = ctk.CTkFrame(win, fg_color="transparent")
        container.pack(fill="x", padx=35)

        for label in labels:
            ctk.CTkLabel(container, text=label, text_color=COLOR_TEXT_LABEL, font=("Arial", 12, "bold"), anchor="w").pack(fill="x", pady=(10, 2))
            ent = ctk.CTkEntry(
                container, 
                show="*" if label == "Password" else None,
                height=38,
                fg_color="#F8FAFC",
                border_color="#E2E8F0",
                text_color="black"
            )
            ent.pack(fill="x")
            entries[label] = ent

        if os.path.exists(DB_CONFIG_FILE):
            with open(DB_CONFIG_FILE, "r") as f:
                saved = f.read().splitlines()
                for label, line in zip(labels, saved):
                    if line: entries[label].insert(0, line)

        def save():
            try:
                with open(DB_CONFIG_FILE, "w") as f:
                    for label in labels:
                        f.write(entries[label].get().strip() + "\n")
                messagebox.showinfo("Saved", "Database configuration updated.")
                win.destroy()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        ctk.CTkButton(
            win, text="Save Connection", command=save, 
            height=45, fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER, font=("Arial", 14, "bold")
        ).pack(pady=30, padx=35, fill="x")

    # ------------------ PDF Selection ------------------
    def select_pdfs(self):
        files = filedialog.askopenfilenames(filetypes=[("PDF Files", "*.pdf")])
        if not files:
            return

        xsampleid = self.xsampleid_entry.get().strip()
        xmachinesample = self.xmachinesample_entry.get().strip()
        xuser = self.xuser_entry.get().strip()
        xcode = self.xcode_entry.get().strip()
        xeqpid = self.xeqpid_entry.get().strip()

        if not all([xsampleid, xmachinesample, xuser, xcode, xeqpid]):
            messagebox.showwarning("Missing Inputs", "All fields in Run Parameters are required.")
            return

        total = len(files)
        self.log_status(f"Starting batch for {total} files...", "INFO")

        for i, filepath in enumerate(files, 1):
            fname = os.path.basename(filepath)
            self.log_status(f"[{i}/{total}] Analyzing: {fname}", "INFO")
            try:
                doc = fitz.open(filepath)
                rows = self.extract_gc_data(doc, filepath, xsampleid, xmachinesample, xuser, xcode, xeqpid)
                if rows:
                    res = self.insert_to_db(rows)
                    tag = "ERROR" if "DB error" in res else "SUCCESS"
                    self.log_status(f"   -> {res}", tag)
                else:
                    self.log_status("   -> No valid GC data found.", "ERROR")
            except Exception as e:
                self.log_status(f"   -> File Error: {e}", "ERROR")

    # ------------------ Extraction (Unchanged) ------------------
    def extract_gc_data(self, doc, filepath, xsampleid, xmachinesample, xuser, xcode, xeqpid):
        all_lines = []
        for page in doc:
            text = page.get_text("text")
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            all_lines.extend(lines)

        first_fname = ""
        first_samplename = ""
        for i, ln in enumerate(all_lines):
            if ln.lower().endswith(".rst"):
                first_fname = ln
                if i + 1 < len(all_lines):
                    first_samplename = all_lines[i + 1]
                break

        compound_positions = []
        for i, ln in enumerate(all_lines):
            if i + 1 < len(all_lines) and all_lines[i + 1] == "Time":
                if ln not in ("File", "Sample", "Name", "Time", "Area", "Averages", "%RSD"):
                    compound_positions.append((i, ln))

        rows = []
        n_lines = len(all_lines)

        for pos, comp in compound_positions:
            j = pos + 1
            numeric_start = None
            for k in range(j, min(j + 30, n_lines)):
                ln = all_lines[k]
                if ln in ("[min]", "[µV·s]", "[min] [µV·s]", "Time", "Area"):
                    continue
                try:
                    float(ln)
                    numeric_start = k
                    break
                except:
                    continue
            if numeric_start is None:
                continue

            floats = []
            for k in range(numeric_start, min(numeric_start + 200, n_lines)):
                ln = all_lines[k]
                if k + 1 < n_lines and all_lines[k + 1] == "Time" and ln not in ("Time", "Area"):
                    break
                if "Tested By" in ln or "Checked By" in ln or ln.startswith("==="):
                    break
                try:
                    f = float(ln)
                    floats.append(f)
                except:
                    if ln in ("Averages", "%RSD"):
                        continue
                    continue

            if len(floats) < 2:
                continue

            if len(floats) % 2 == 1:
                floats = floats[:-1]

            avg_time = None
            avg_area = None
            if len(floats) >= 4:
                last_time = floats[-2]
                last_area = floats[-1]
                if (abs(last_time) < 1.0) and (abs(last_area) < 100.0):
                    avg_time = floats[-4]
                    avg_area = floats[-3]
                else:
                    avg_time = floats[-2]
                    avg_area = floats[-1]
            else:
                avg_time = floats[-2]
                avg_area = floats[-1]

            try:
                avg_time = float(avg_time)
                avg_area = float(avg_area)
            except:
                continue

            rows.append({
                "xsampleid": xsampleid,
                "xmachinesample": xmachinesample,
                "xuser": xuser,
                "xcode": xcode,
                "xeqpid": xeqpid,
                "filename": first_fname,
                "sample_name": first_samplename,
                "time": avg_time,
                "xarea": avg_area,
                "xcompname": comp,
            })

        return rows

    # ------------------ Database Insert (Unchanged) ------------------
    def insert_to_db(self, rows):
        try:
            with open(DB_CONFIG_FILE, "r") as f:
                host, port, user, pwd, db = f.read().splitlines()
            conn = mysql.connector.connect(
                host=host, port=port, user=user, password=pwd, database=db
            )
            cursor = conn.cursor()

            sql = """
                INSERT INTO gc_rawdata (
                    xsampleid, xmachinesample, xuser, xcode, xeqpid,
                    filename, sample_name, time, xarea, xcompname
                ) VALUES (
                    %(xsampleid)s, %(xmachinesample)s, %(xuser)s, %(xcode)s, %(xeqpid)s,
                    %(filename)s, %(sample_name)s, %(time)s, %(xarea)s, %(xcompname)s
                )
            """

            for row in rows:
                cursor.execute(sql, row)
            conn.commit()
            conn.close()
            return f"Inserted {len(rows)} rows into gc_rawdata."
        except Exception as e:
            return f"DB error: {e}"

    # ------------------ Logger ------------------
    def log_status(self, msg, type="INFO"):
        now = datetime.now().strftime("%H:%M:%S")
        self.status_box.insert("end", f"[{now}] {msg}\n", type)
        self.status_box.see("end")


if __name__ == "__main__":
    app = GCRawDataExtractor()
    app.mainloop()