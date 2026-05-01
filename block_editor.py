import tkinter as tk
from tkinter import messagebox, filedialog
import json
import math
from dataclasses import dataclass, asdict
from typing import List, Optional, Tuple

# Constants
GRID_SIZE = 20
NODE_RADIUS = 6
BLOCK_WIDTH = 120
BLOCK_HEIGHT = 60

# Colors
BG_COLOR = '#1e1e1e'
SIDEBAR_COLOR = '#252526'
TOOLBAR_COLOR = '#2d2d30'
BLOCK_COLOR = '#2d2d30'
BLOCK_SELECTED = '#3c3c3c'
BORDER_COLOR = '#3e3e42'
BORDER_SELECTED = '#007acc'
TEXT_COLOR = '#e0e0e0'
NODE_COLOR = '#888888'
NODE_SELECTED = '#ff6b6b'

@dataclass
class Block:
    id: int
    x: int
    y: int
    width: int
    height: int
    text: str = ''
    type: str = 'default'

@dataclass
class FreeNode:
    id: int
    x: int
    y: int
    direction: int = 0  # Default value for backward compatibility

@dataclass
class Connection:
    id: int
    from_node_id: int
    to_node_id: int

class State:
    def __init__(self):
        self.blocks: List[Block] = []
        self.free_nodes: List[FreeNode] = []
        self.connections: List[Connection] = []
        self.history = []
        self.history_index = -1
        self.selected_block: Optional[int] = None
        self.selected_node: Optional[int] = None
        self.next_block_id = 1
        self.next_node_id = 1
        self.next_connection_id = 1
        self.load()

    def add_block(self, x, y, width, height, text, type_='default'):
        block = Block(
            id=self.next_block_id,
            x=x, y=y,
            width=width, height=height,
            text=text, type=type_
        )
        self.next_block_id += 1
        self.blocks.append(block)
        self.save_history()
        return block

    def update_block(self, block_id, **kwargs):
        block = next((b for b in self.blocks if b.id == block_id), None)
        if block:
            for key, value in kwargs.items():
                setattr(block, key, value)
            self.save_history()

    def remove_block(self, block_id):
        self.blocks = [b for b in self.blocks if b.id != block_id]
        if self.selected_block == block_id:
            self.selected_block = None
        self.save_history()

    def add_free_node(self, x, y):
        node = FreeNode(id=self.next_node_id, x=x, y=y)
        self.next_node_id += 1
        self.free_nodes.append(node)
        self.save_history()
        return node

    def update_free_node(self, node_id, x, y):
        node = next((n for n in self.free_nodes if n.id == node_id), None)
        if node:
            node.x = x
            node.y = y
            self.save_history()

    def remove_free_node(self, node_id):
        self.free_nodes = [n for n in self.free_nodes if n.id != node_id]
        if self.selected_node == node_id:
            self.selected_node = None
        self.save_history()

    def add_connection(self, from_node_id, to_node_id):
        # Перевіряємо чи такого з'єднання вже не існує
        exists = any(c for c in self.connections if 
                    (c.from_node_id == from_node_id and c.to_node_id == to_node_id) or
                    (c.from_node_id == to_node_id and c.to_node_id == from_node_id))
        if not exists and from_node_id != to_node_id:
            connection = Connection(id=self.next_connection_id, 
                                   from_node_id=from_node_id, 
                                   to_node_id=to_node_id)
            self.next_connection_id += 1
            self.connections.append(connection)
            self.save_history()
            return connection
        return None

    def remove_connection(self, conn_id):
        self.connections = [c for c in self.connections if c.id != conn_id]
        self.save_history()

    def get_node_connections(self, node_id):
        return [c for c in self.connections if c.from_node_id == node_id or c.to_node_id == node_id]

    def save_history(self):
        self.history_index += 1
        self.history = self.history[:self.history_index]
        self.history.append({
            'blocks': [asdict(b) for b in self.blocks],
            'free_nodes': [asdict(n) for n in self.free_nodes],
            'connections': [asdict(c) for c in self.connections]
        })

    def undo(self):
        if self.history_index > 0:
            self.history_index -= 1
            self._restore_history()

    def redo(self):
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            self._restore_history()

    def _restore_history(self):
        state = self.history[self.history_index]
        self.blocks = [Block(**b) for b in state['blocks']]
        self.free_nodes = [FreeNode(**n) for n in state['free_nodes']]
        self.connections = [Connection(**c) for c in state.get('connections', [])]

    def clear(self):
        self.blocks = []
        self.free_nodes = []
        self.connections = []
        self.selected_block = None
        self.selected_node = None
        self.history = []
        self.history_index = -1
        self.next_block_id = 1
        self.next_node_id = 1
        self.next_connection_id = 1
        self.save()

    def save(self):
        data = {
            'blocks': [asdict(b) for b in self.blocks],
            'free_nodes': [asdict(n) for n in self.free_nodes],
            'connections': [asdict(c) for c in self.connections],
            'next_block_id': self.next_block_id,
            'next_node_id': self.next_node_id,
            'next_connection_id': self.next_connection_id
        }
        try:
            with open('diagram.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Помилка при збереженні: {e}")

    def load(self):
        try:
            with open('diagram.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.blocks = [Block(**b) for b in data.get('blocks', [])]
                self.free_nodes = [FreeNode(**n) for n in data.get('free_nodes', [])]
                self.connections = [Connection(**c) for c in data.get('connections', [])]
                self.next_block_id = data.get('next_block_id', 1)
                self.next_node_id = data.get('next_node_id', 1)
                self.next_connection_id = data.get('next_connection_id', 1)
                self.save_history()
        except FileNotFoundError:
            pass
        except Exception as e:
            print(f"Помилка при завантаженні: {e}")

    def export_json(self):
        data = {
            'blocks': [asdict(b) for b in self.blocks],
            'free_nodes': [asdict(n) for n in self.free_nodes],
            'connections': [asdict(c) for c in self.connections]
        }
        return json.dumps(data, indent=2, ensure_ascii=False)

    def import_json(self, json_str):
        data = json.loads(json_str)
        self.blocks = [Block(**b) for b in data.get('blocks', [])]
        self.free_nodes = [FreeNode(**n) for n in data.get('free_nodes', [])]
        self.connections = [Connection(**c) for c in data.get('connections', [])]
        self.next_block_id = max([b.id for b in self.blocks], default=0) + 1
        self.next_node_id = max([n.id for n in self.free_nodes], default=0) + 1
        self.next_connection_id = max([c.id for c in self.connections], default=0) + 1
        self.save_history()
        self.save()


class BlockDiagramEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("Block Diagram Editor")
        self.root.geometry("1400x800")
        self.root.configure(bg=BG_COLOR)
        
        self.state = State()
        
        self.dragged_block = None
        self.dragged_node = None
        self.drag_offset = (0, 0)
        self.resizing = False
        self.resize_start = None
        self.context_x = 0
        self.context_y = 0
        
        # Режим з'єднання
        self.connection_mode = False
        self.connection_from_node = None
        self.connection_current_pos = (0, 0)
        
        self.setup_ui()
        self.bind_events()

    def setup_ui(self):
        # Main container
        main_frame = tk.Frame(self.root, bg=BG_COLOR)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Sidebar
        sidebar = tk.Frame(main_frame, bg=SIDEBAR_COLOR, width=280)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)
        
        title = tk.Label(sidebar, text="БЛОКИ", font=("Arial", 10, "bold"), 
                        bg=SIDEBAR_COLOR, fg='#858585')
        title.pack(pady=10, padx=10)
        
        buttons_frame = tk.Frame(sidebar, bg=SIDEBAR_COLOR)
        buttons_frame.pack(padx=8, pady=5, fill=tk.BOTH)
        
        block_types = [
            ("Звичайний блок", "default", (BLOCK_WIDTH, BLOCK_HEIGHT)),
            ("Широкий блок", "wide", (160, BLOCK_HEIGHT)),
            ("Висок блок", "tall", (BLOCK_WIDTH, 100)),
            ("Коло", "circle", (80, 80))
        ]
        
        for name, type_, size in block_types:
            btn = tk.Button(buttons_frame, text=name, 
                           command=lambda t=type_, s=size: self.add_block(t, s),
                           bg='#3c3c3c', fg=TEXT_COLOR, 
                           activebackground='#464647',
                           border=1, relief=tk.SOLID)
            btn.pack(fill=tk.X, pady=4)
        
        # Main container
        right_frame = tk.Frame(main_frame, bg=BG_COLOR)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Toolbar
        toolbar = tk.Frame(right_frame, bg=TOOLBAR_COLOR, height=50)
        toolbar.pack(side=tk.TOP, fill=tk.X)
        toolbar.pack_propagate(False)
        
        label = tk.Label(toolbar, text="Додаткові інструменти", 
                        bg=TOOLBAR_COLOR, fg='#858585', font=("Arial", 10))
        label.pack(side=tk.LEFT, padx=16, pady=10)
        
        sep = tk.Frame(toolbar, bg=BORDER_COLOR, width=1, height=24)
        sep.pack(side=tk.LEFT, padx=4, pady=13)
        
        tools = [
            ("💾 Зберегти", self.save_file),
            ("📂 Завантажити", self.load_file),
            ("🗑️ Очистити", self.clear_all),
            ("↶ Скасувати", self.undo),
            ("↷ Повторити", self.redo)
        ]
        
        for text, cmd in tools:
            btn = tk.Button(toolbar, text=text, command=cmd,
                           bg='#3c3c3c', fg=TEXT_COLOR,
                           activebackground='#464647',
                           border=1, relief=tk.SOLID)
            btn.pack(side=tk.LEFT, padx=4, pady=10)
        
        # Canvas
        canvas_frame = tk.Frame(right_frame, bg=BG_COLOR)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(canvas_frame, bg=BG_COLOR, highlightthickness=0, 
                               cursor="arrow")
        self.canvas.pack(fill=tk.BOTH, expand=True)

    def bind_events(self):
        self.canvas.bind("<Button-1>", self.on_left_click)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_left_release)
        self.canvas.bind("<Button-3>", self.on_right_click)
        self.canvas.bind("<Motion>", self.on_mouse_move)
        self.root.bind("<Control-z>", lambda e: self.undo())
        self.root.bind("<Control-y>", lambda e: self.redo())

    def get_mouse_pos(self, event):
        return event.x, event.y

    def snap_to_grid(self, x, y):
        return (round(x / GRID_SIZE) * GRID_SIZE, 
                round(y / GRID_SIZE) * GRID_SIZE)

    def point_in_block(self, x, y, block):
        return (block.x <= x <= block.x + block.width and
                block.y <= y <= block.y + block.height)

    def distance_to_node(self, x, y, node):
        return math.sqrt((x - node.x) ** 2 + (y - node.y) ** 2)

    def on_left_click(self, event):
        x, y = self.get_mouse_pos(event)
        
        # Якщо у режимі з'єднання
        if self.connection_mode:
            for node in self.state.free_nodes:
                if self.distance_to_node(x, y, node) < NODE_RADIUS + 4:
                    if self.connection_from_node and node.id != self.connection_from_node.id:
                        # Створюємо з'єднання
                        self.state.add_connection(self.connection_from_node.id, node.id)
                        self.connection_mode = False
                        self.connection_from_node = None
                        self.draw()
                        self.state.save()
                    return
            # Скасуємо режим з'єднання якщо клік поза вузлом
            self.connection_mode = False
            self.connection_from_node = None
            self.draw()
            return
        
        # Check free nodes
        for node in self.state.free_nodes:
            if self.distance_to_node(x, y, node) < NODE_RADIUS + 4:
                self.dragged_node = node
                self.state.selected_node = node.id
                self.draw()
                return
        
        # Check blocks
        for block in self.state.blocks:
            if self.point_in_block(x, y, block):
                self.state.selected_block = block.id
                self.state.selected_node = None
                
                # Check resize handle
                if (x > block.x + block.width - 12 and 
                    y > block.y + block.height - 12):
                    self.resizing = True
                    self.resize_start = {
                        'x': x, 'y': y,
                        'width': block.width,
                        'height': block.height,
                        'block_id': block.id
                    }
                else:
                    self.dragged_block = block
                    self.drag_offset = (x - block.x, y - block.y)
                
                self.draw()
                return
        
        self.state.selected_block = None
        self.state.selected_node = None
        self.draw()

    def on_mouse_drag(self, event):
        x, y = self.get_mouse_pos(event)
        
        # Якщо у режимі з'єднання, оновлюємо позицію лінії
        if self.connection_mode:
            self.connection_current_pos = (x, y)
            self.draw()
            return
        
        # Move free node
        if self.dragged_node:
            x, y = self.snap_to_grid(x, y)
            self.state.update_free_node(self.dragged_node.id, x, y)
            self.draw()
            return
        
        # Resize block
        if self.resizing and self.resize_start:
            new_width = max(60, self.resize_start['width'] + 
                          (x - self.resize_start['x']))
            new_height = max(40, self.resize_start['height'] + 
                           (y - self.resize_start['y']))
            self.state.update_block(self.resize_start['block_id'],
                                   width=new_width, height=new_height)
            self.draw()
            return
        
        # Move block
        if self.dragged_block:
            new_x = x - self.drag_offset[0]
            new_y = y - self.drag_offset[1]
            new_x, new_y = self.snap_to_grid(new_x, new_y)
            self.state.update_block(self.dragged_block.id, x=new_x, y=new_y)
            self.draw()

    def on_left_release(self, event):
        # Скасуємо режим з'єднання при відпусканні мишки
        if self.connection_mode:
            self.connection_mode = False
            self.connection_from_node = None
            try:
                self.canvas.config(cursor="arrow")
            except:
                pass
            self.draw()
            return
        
        self.dragged_block = None
        self.dragged_node = None
        self.resizing = False
        self.resize_start = None
        self.state.save()

    def on_mouse_move(self, event):
        x, y = self.get_mouse_pos(event)
        
        if self.state.selected_block:
            block = next((b for b in self.state.blocks 
                         if b.id == self.state.selected_block), None)
            if block and x > block.x + block.width - 12 and y > block.y + block.height - 12:
                try:
                    self.canvas.config(cursor="sizing")
                except:
                    pass  # Cursor might not be supported on this platform
            else:
                try:
                    self.canvas.config(cursor="arrow")
                except:
                    pass

    def on_right_click(self, event):
        x, y = self.get_mouse_pos(event)
        self.context_x, self.context_y = x, y
        
        # Check blocks
        for block in self.state.blocks:
            if self.point_in_block(x, y, block):
                self.state.selected_block = block.id
                self.show_block_menu(event)
                return
        
        # Check nodes
        for node in self.state.free_nodes:
            if self.distance_to_node(x, y, node) < NODE_RADIUS + 4:
                self.state.selected_node = node.id
                self.show_node_menu(event)
                return
        
        # Empty space
        self.show_canvas_menu(event)

    def show_block_menu(self, event):
        menu = tk.Menu(self.root, tearoff=False, bg=TOOLBAR_COLOR, fg=TEXT_COLOR)
        menu.add_command(label="Редагувати текст", command=self.edit_block_text)
        menu.add_command(label="Видалити блок", command=self.delete_block)
        menu.add_command(label="Дублювати", command=self.duplicate_block)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def show_node_menu(self, event):
        menu = tk.Menu(self.root, tearoff=False, bg=TOOLBAR_COLOR, fg=TEXT_COLOR)
        menu.add_command(label="Провести вузол", command=self.start_connection)
        menu.add_command(label="Видалити вузол", command=self.delete_node)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def show_canvas_menu(self, event):
        menu = tk.Menu(self.root, tearoff=False, bg=TOOLBAR_COLOR, fg=TEXT_COLOR)
        menu.add_command(label="Створити вузол", command=self.create_node)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def add_block(self, type_, size):
        dialog = tk.Toplevel(self.root)
        dialog.title("Введіть текст блоку")
        dialog.geometry("300x120")
        dialog.configure(bg=SIDEBAR_COLOR)
        
        label = tk.Label(dialog, text="Текст для блоку:", 
                        bg=SIDEBAR_COLOR, fg=TEXT_COLOR)
        label.pack(pady=10)
        
        entry = tk.Entry(dialog, bg='#3c3c3c', fg=TEXT_COLOR, 
                        insertbackground=TEXT_COLOR)
        entry.pack(fill=tk.X, padx=10, pady=5)
        entry.focus()
        
        def confirm():
            text = entry.get()
            x = 100 + (self.state.next_block_id % 5) * 30
            y = 100 + (self.state.next_block_id % 3) * 30
            self.state.add_block(x, y, size[0], size[1], text, type_)
            self.draw()
            self.state.save()
            dialog.destroy()
        
        def cancel():
            dialog.destroy()
        
        btn_frame = tk.Frame(dialog, bg=SIDEBAR_COLOR)
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="Додати", command=confirm,
                 bg='#007acc', fg=TEXT_COLOR).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Скасувати", command=cancel,
                 bg='#3c3c3c', fg=TEXT_COLOR).pack(side=tk.LEFT, padx=5)
        
        entry.bind('<Return>', lambda e: confirm())
        entry.bind('<Escape>', lambda e: cancel())

    def edit_block_text(self):
        block = next((b for b in self.state.blocks 
                     if b.id == self.state.selected_block), None)
        if not block:
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Редагувати текст")
        dialog.geometry("300x120")
        dialog.configure(bg=SIDEBAR_COLOR)
        
        label = tk.Label(dialog, text="Текст блоку:", 
                        bg=SIDEBAR_COLOR, fg=TEXT_COLOR)
        label.pack(pady=10)
        
        entry = tk.Entry(dialog, bg='#3c3c3c', fg=TEXT_COLOR,
                        insertbackground=TEXT_COLOR)
        entry.pack(fill=tk.X, padx=10, pady=5)
        entry.insert(0, block.text)
        entry.focus()
        entry.select_range(0, tk.END)
        
        def confirm():
            self.state.update_block(self.state.selected_block, text=entry.get())
            self.draw()
            self.state.save()
            dialog.destroy()
        
        def cancel():
            dialog.destroy()
        
        btn_frame = tk.Frame(dialog, bg=SIDEBAR_COLOR)
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="Зберегти", command=confirm,
                 bg='#007acc', fg=TEXT_COLOR).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Скасувати", command=cancel,
                 bg='#3c3c3c', fg=TEXT_COLOR).pack(side=tk.LEFT, padx=5)
        
        entry.bind('<Return>', lambda e: confirm())
        entry.bind('<Escape>', lambda e: cancel())

    def delete_block(self):
        if self.state.selected_block:
            self.state.remove_block(self.state.selected_block)
            self.draw()
            self.state.save()

    def duplicate_block(self):
        block = next((b for b in self.state.blocks 
                     if b.id == self.state.selected_block), None)
        if block:
            self.state.add_block(block.x + 20, block.y + 20, 
                               block.width, block.height, 
                               block.text, block.type)
            self.draw()
            self.state.save()

    def create_node(self):
        x, y = self.snap_to_grid(self.context_x, self.context_y)
        self.state.add_free_node(x, y)
        self.draw()
        self.state.save()

    def delete_node(self):
        if self.state.selected_node:
            self.state.remove_free_node(self.state.selected_node)
            self.draw()
            self.state.save()

    def start_connection(self):
        if self.state.selected_node:
            node = next((n for n in self.state.free_nodes 
                        if n.id == self.state.selected_node), None)
            if node:
                self.connection_mode = True
                self.connection_from_node = node
                try:
                    self.canvas.config(cursor="crosshair")
                except:
                    pass
                self.draw()

    def clear_all(self):
        if messagebox.askyesno("Підтвердження", "Видалити все?"):
            self.state.clear()
            self.draw()

    def save_file(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(self.state.export_json())
                messagebox.showinfo("Успіх", "Файл збережено")
            except Exception as e:
                messagebox.showerror("Помилка", f"Не вдалося зберегти: {e}")

    def load_file(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.state.import_json(f.read())
                self.draw()
                messagebox.showinfo("Успіх", "Файл завантажено")
            except Exception as e:
                messagebox.showerror("Помилка", f"Не вдалося завантажити: {e}")

    def undo(self):
        self.state.undo()
        self.draw()

    def redo(self):
        self.state.redo()
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        self.draw_grid()
        self.draw_blocks()
        self.draw_connections()
        self.draw_free_nodes()
        # Малюємо лінію під час проведення
        if self.connection_mode and self.connection_from_node:
            self.draw_connection_line()

    def draw_grid(self):
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        
        if w <= 1 or h <= 1:
            return
        
        for x in range(0, w, GRID_SIZE):
            self.canvas.create_line(x, 0, x, h, fill='#3e3e42', width=1)
        
        for y in range(0, h, GRID_SIZE):
            self.canvas.create_line(0, y, w, y, fill='#3e3e42', width=1)

    def draw_blocks(self):
        for block in self.state.blocks:
            is_selected = self.state.selected_block == block.id
            
            bg = BLOCK_SELECTED if is_selected else BLOCK_COLOR
            border = BORDER_SELECTED if is_selected else BORDER_COLOR
            width = 2 if is_selected else 1
            
            self.canvas.create_rectangle(
                block.x, block.y,
                block.x + block.width,
                block.y + block.height,
                fill=bg, outline=border, width=width
            )
            
            if block.text:
                self.canvas.create_text(
                    block.x + block.width // 2,
                    block.y + block.height // 2,
                    text=block.text, fill=TEXT_COLOR,
                    font=("Arial", 11, "bold")
                )
            
            if is_selected:
                self.canvas.create_rectangle(
                    block.x + block.width - 12,
                    block.y + block.height - 12,
                    block.x + block.width,
                    block.y + block.height,
                    fill=BORDER_SELECTED
                )

    def draw_free_nodes(self):
        for node in self.state.free_nodes:
            is_selected = self.state.selected_node == node.id
            color = NODE_SELECTED if is_selected else NODE_COLOR
            
            self.canvas.create_oval(
                node.x - (NODE_RADIUS + 2),
                node.y - (NODE_RADIUS + 2),
                node.x + (NODE_RADIUS + 2),
                node.y + (NODE_RADIUS + 2),
                fill=color, outline=color
            )

    def draw_connections(self):
        # Create lookup dict for better performance
        nodes_dict = {n.id: n for n in self.state.free_nodes}
        
        for conn in self.state.connections:
            from_node = nodes_dict.get(conn.from_node_id)
            to_node = nodes_dict.get(conn.to_node_id)
            
            if from_node and to_node:
                self.canvas.create_line(
                    from_node.x, from_node.y,
                    to_node.x, to_node.y,
                    fill='#555556', width=2
                )
                # Рисуємо стрілку
                dx = to_node.x - from_node.x
                dy = to_node.y - from_node.y
                if dx != 0 or dy != 0:
                    angle = math.atan2(dy, dx)
                    arrow_size = 10
                    p1_x = to_node.x - arrow_size * math.cos(angle - math.pi/6)
                    p1_y = to_node.y - arrow_size * math.sin(angle - math.pi/6)
                    p2_x = to_node.x - arrow_size * math.cos(angle + math.pi/6)
                    p2_y = to_node.y - arrow_size * math.sin(angle + math.pi/6)
                    self.canvas.create_polygon(
                        to_node.x, to_node.y,
                        p1_x, p1_y,
                        p2_x, p2_y,
                        fill='#555556', outline='#555556'
                    )

    def draw_connection_line(self):
        if self.connection_from_node:
            self.canvas.create_line(
                self.connection_from_node.x,
                self.connection_from_node.y,
                self.connection_current_pos[0],
                self.connection_current_pos[1],
                fill='#007acc', width=2, dash=(4, 4)
            )


def main():
    root = tk.Tk()
    app = BlockDiagramEditor(root)
    app.draw()
    root.mainloop()


if __name__ == "__main__":
    main()
