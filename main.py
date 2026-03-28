import tkinter as tk
from tkinter import messagebox, font as tkfont
import db

# Colors
BG_APP = "#F3F4F6"
BG_COL = "#E5E7EB"
BG_CARD = "#FFFFFF"
TEXT_COLOR = "#111827"
BUTTON_BG = "#3B82F6"
BUTTON_FG = "#FFFFFF"

COLUMN_NAMES = ["To Do", "In Progress", "Done"]

class TaskDialog(tk.Toplevel):
    def __init__(self, parent, task=None):
        super().__init__(parent)
        self.task = task
        self.result = None
        self.title_var = tk.StringVar()
        if task:
            self.title("Edit Task")
            self.title_var.set(task['title'])
        else:
            self.title("Add Task")
            
        self.geometry("400x300")
        self.configure(bg=BG_APP)
        self.transient(parent)
        self.grab_set()

        # Layout
        tk.Label(self, text="Title:", bg=BG_APP, fg=TEXT_COLOR, font=("Arial", 10, "bold")).pack(anchor="w", padx=20, pady=(20, 5))
        tk.Entry(self, textvariable=self.title_var, font=("Arial", 10)).pack(fill="x", padx=20)
        
        tk.Label(self, text="Description:", bg=BG_APP, fg=TEXT_COLOR, font=("Arial", 10, "bold")).pack(anchor="w", padx=20, pady=(15, 5))
        self.desc_text = tk.Text(self, font=("Arial", 10), height=5)
        self.desc_text.pack(fill="both", expand=True, padx=20)
        if task and task['description']:
            self.desc_text.insert("1.0", task['description'])

        btn_frame = tk.Frame(self, bg=BG_APP)
        btn_frame.pack(fill="x", pady=20)
        
        save_btn = tk.Button(btn_frame, text="Save", bg=BUTTON_BG, fg=BUTTON_FG, font=("Arial", 10, "bold"), relief="flat", command=self.on_save)
        save_btn.pack(side="right", padx=20)
        cancel_btn = tk.Button(btn_frame, text="Cancel", font=("Arial", 10), relief="flat", command=self.destroy)
        cancel_btn.pack(side="right", padx=5)

    def on_save(self):
        title = self.title_var.get().strip()
        description = self.desc_text.get("1.0", tk.END).strip()
        if not title:
            messagebox.showwarning("Warning", "Title is required.", parent=self)
            return
        self.result = (title, description)
        self.destroy()

class TaskCard(tk.Frame):
    def __init__(self, parent, task, app_callback):
        # We use highlightbackground and highlightthickness to simulate a border
        super().__init__(parent, bg=BG_CARD, highlightbackground="#D1D5DB", highlightthickness=1)
        self.task = task
        self.app_callback = app_callback
        
        self.pack(fill="x", padx=10, pady=5, ipadx=5, ipady=5)
        
        # Details
        title_font = tkfont.Font(family="Arial", size=11, weight="bold")
        desc_font = tkfont.Font(family="Arial", size=9)
        
        tk.Label(self, text=task['title'], bg=BG_CARD, fg=TEXT_COLOR, font=title_font, anchor="w", wraplength=230).pack(fill="x", anchor="w", padx=5, pady=(5, 0))
        if task['description']:
            # Replace newlines for snippet
            desc_snippet = task['description'].replace('\n', ' ')
            if len(desc_snippet) > 80:
                desc_snippet = desc_snippet[:77] + "..."
            tk.Label(self, text=desc_snippet, bg=BG_CARD, fg="#4B5563", font=desc_font, anchor="w", justify="left", wraplength=230).pack(fill="x", anchor="w", padx=5, pady=(2, 0))
            
        # Action Buttons
        btn_frame = tk.Frame(self, bg=BG_CARD)
        btn_frame.pack(fill="x", padx=5, pady=(8, 5))
        
        # Navigation
        col_idx = COLUMN_NAMES.index(task['status'])
        if col_idx > 0:
            tk.Button(btn_frame, text="←", font=("Arial", 8), command=lambda: self.move_task(-1), relief="flat", bg="#E5E7EB", fg=TEXT_COLOR, activebackground="#D1D5DB").pack(side="left", padx=(0, 2))
        if col_idx < len(COLUMN_NAMES) - 1:
            tk.Button(btn_frame, text="→", font=("Arial", 8), command=lambda: self.move_task(1), relief="flat", bg="#E5E7EB", fg=TEXT_COLOR, activebackground="#D1D5DB").pack(side="left", padx=(0, 2))
            
        # Edit/Delete
        tk.Button(btn_frame, text="Delete", font=("Arial", 8), command=self.delete_task, relief="flat", bg="#FEE2E2", fg="#991B1B", activebackground="#FCA5A5").pack(side="right")
        tk.Button(btn_frame, text="Edit", font=("Arial", 8), command=self.edit_task, relief="flat", bg="#E5E7EB", fg=TEXT_COLOR, activebackground="#D1D5DB").pack(side="right", padx=(0, 5))

    def move_task(self, direction):
        col_idx = COLUMN_NAMES.index(self.task['status'])
        new_status = COLUMN_NAMES[col_idx + direction]
        db.update_task_status(self.task['id'], new_status)
        self.app_callback() # Refresh

    def delete_task(self):
        if messagebox.askyesno("Confirm Delete", f"Delete task '{self.task['title']}'?"):
            db.delete_task(self.task['id'])
            self.app_callback()

    def edit_task(self):
        self.app_callback(edit_task_id=self.task)

class KanbanApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kanban Task Manager")
        self.geometry("950x650")
        self.configure(bg=BG_APP)
        self.minsize(800, 500)
        
        db.init_db()
        
        self.build_ui()
        self.refresh_board()

    def build_ui(self):
        # Header
        header = tk.Frame(self, bg=BG_APP, pady=15, padx=20)
        header.pack(fill="x")
        
        title_font = tkfont.Font(family="Arial", size=20, weight="bold")
        tk.Label(header, text="Kanban Board", font=title_font, bg=BG_APP, fg=TEXT_COLOR).pack(side="left")
        
        tk.Button(header, text="+ Add Task", bg=BUTTON_BG, fg=BUTTON_FG, font=("Arial", 10, "bold"), relief="flat", padx=15, pady=5, activebackground="#2563EB", activeforeground="white", command=self.add_task).pack(side="right")
        
        # Main Board
        self.board_frame = tk.Frame(self, bg=BG_APP, padx=15, pady=10)
        self.board_frame.pack(fill="both", expand=True)
        
        self.columns = {}
        for i, col_name in enumerate(COLUMN_NAMES):
            self.board_frame.columnconfigure(i, weight=1, uniform="col")
            
            # Column container
            col_frame = tk.Frame(self.board_frame, bg=BG_COL, highlightbackground="#D1D5DB", highlightthickness=1)
            col_frame.grid(row=0, column=i, sticky="nsew", padx=10, pady=5)
            
            # Column header
            header_lbl = tk.Label(col_frame, text=col_name.upper(), font=("Arial", 11, "bold"), bg=BG_COL, fg="#4B5563", pady=15)
            header_lbl.pack(fill="x")
            
            # Cards container can just be a Frame inside a minimal Canvas or just a straight Frame 
            # (since standard Tkinter frames don't scroll natively, we'll keep it simple for now as it scales downward)
            cards_container = tk.Frame(col_frame, bg=BG_COL)
            cards_container.pack(fill="both", expand=True, pady=(0, 10))
            self.columns[col_name] = cards_container

    def refresh_board(self):
        # Clear existing cards
        for container in self.columns.values():
            for widget in container.winfo_children():
                widget.destroy()
                
        tasks = db.get_tasks()
        # Create card for each task
        for task in tasks:
            status = task['status']
            if status in self.columns:
                TaskCard(self.columns[status], task, self.handle_card_action)
                
    def handle_card_action(self, edit_task_id=None):
        if edit_task_id:
            dialog = TaskDialog(self, edit_task_id)
            self.wait_window(dialog)
            if dialog.result:
                title, desc = dialog.result
                db.update_task_details(edit_task_id['id'], title, desc)
        self.refresh_board()

    def add_task(self):
        dialog = TaskDialog(self)
        self.wait_window(dialog)
        if dialog.result:
            title, desc = dialog.result
            db.add_task(title, desc)
            self.refresh_board()

if __name__ == "__main__":
    app = KanbanApp()
    app.mainloop()
