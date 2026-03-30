import ast
import json
import tkinter as tk
from tkinter import scrolledtext

# =============================================================================
# MOTOR DE TRADUCCIÓN (BACK-END)
# =============================================================================
class PythonToCSharp(ast.NodeVisitor):
    def __init__(self):
        self.csharp_lines = []
        self.symbols = {}
        self.operators = {
            ast.Add: "+", 
            ast.Sub: "-", 
            ast.Mult: "*", 
            ast.Div: "/",
            ast.Pow: "Math.Pow"
        }

    def visit_Assign(self, node):
        for target in node.targets:
            if isinstance(target, ast.Name):
                var_name = target.id
                # Tabla de Símbolos: Guardamos el nombre y el tipo inferido
                self.symbols[var_name] = {
                    "type": "double",
                    "scope": "local",
                    "initialized": True
                }
                
                valor_traducido = self.resolve_value(node.value)
                linea = f"        var {var_name} = {valor_traducido};"
                self.csharp_lines.append(linea)

    def resolve_value(self, node):
        if isinstance(node, ast.Call) and getattr(node.func, 'id', '') == 'float':
            if node.args and (isinstance(node.args, ast.Call)):
                inner_call = node.args
                if getattr(inner_call.func, 'id', '') == 'input':
                    prompt = inner_call.args.value if inner_call.args else ""
                    return f'double.Parse(Console.ReadLine() /* {prompt} */)'

        if isinstance(node, ast.BinOp):
            left = self.resolve_value(node.left)
            op_sym = self.operators.get(type(node.op), "?")
            right = self.resolve_value(node.right)
            return f"{left} {op_sym} {right}"

        if isinstance(node, ast.Name):
            return node.id

        if isinstance(node, ast.Constant):
            return f'"{node.value}"' if isinstance(node.value, str) else str(node.value)

        return "null"

    def visit_Expr(self, node):
        if isinstance(node.value, ast.Call) and getattr(node.value.func, 'id', '') == 'print':
            args = node.value.args if node.value.args else None
            if isinstance(args, ast.JoinedStr):
                content = ""
                for part in args.values:
                    if isinstance(part, ast.Constant):
                        content += str(part.value)
                    elif isinstance(part, ast.FormattedValue):
                        content += "{" + self.resolve_value(part.value) + "}"
                self.csharp_lines.append(f'        Console.WriteLine($"{content}");')
            elif args:
                val = self.resolve_value(args)
                self.csharp_lines.append(f'        Console.WriteLine({val});')

# =============================================================================
# INTERFAZ GRÁFICA (GUI)
# =============================================================================
class CompiladorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema Compilador Profesional - Python a C#")
        self.root.geometry("1400x850")
        self.root.configure(bg="#1e1e1e")

        # Botón principal
        btn_frame = tk.Frame(root, bg="#1e1e1e")
        btn_frame.pack(fill=tk.X)
        tk.Button(btn_frame, text="COMPILAR Y ANALIZAR", command=self.compilar, 
                  bg="#4CAF50", fg="white", font=("Segoe UI", 10, "bold"), padx=30, pady=5).pack(pady=10)

        self.paned = tk.PanedWindow(root, orient=tk.HORIZONTAL, bg="#333", sashwidth=4)
        self.paned.pack(fill=tk.BOTH, expand=True)

        # PANEL IZQUIERDO: Editor
        self.txt_edit = self.crear_panel_editor("FUERTE (PYTHON)")
        self.txt_edit.insert("1.0", "x = 10\ny = 20\nsuma = x + y\nprint(f\"Resultado: {suma}\")")

        # PANEL DERECHO: Grid de 4 Salidas
        self.grid_out = tk.Frame(self.paned, bg="#1e1e1e")
        self.paned.add(self.grid_out)

        self.p1 = self.crear_grid_p("1. TOKENS (LEXER)", 0, 0, "#dcdcaa")
        self.p2 = self.crear_grid_p("2. ESTRUCTURA AST (PARSER)", 0, 1, "#ce9178")
        self.p3 = self.crear_grid_p("3. TABLA DE SÍMBOLOS (SEMÁNTICO)", 1, 0, "#4ec9b0")
        self.p4 = self.crear_grid_p("4. CÓDIGO FINAL (C#)", 1, 1, "#569cd6")

    def crear_panel_editor(self, titulo):
        f = tk.Frame(self.paned, bg="#1e1e1e")
        tk.Label(f, text=titulo, bg="#333333", fg="white", font=("Arial", 9, "bold")).pack(fill=tk.X)
        t = scrolledtext.ScrolledText(f, width=40, bg="#1e1e1e", fg="#d4d4d4", font=("Consolas", 11), insertbackground="white")
        t.pack(fill=tk.BOTH, expand=True)
        self.paned.add(f)
        return t

    def crear_grid_p(self, titulo, r, c, color):
        f = tk.Frame(self.grid_out, bg="#1e1e1e", bd=1, relief=tk.RIDGE)
        f.grid(row=r, column=c, sticky="nsew", padx=2, pady=2)
        self.grid_out.grid_rowconfigure(r, weight=1)
        self.grid_out.grid_columnconfigure(c, weight=1)
        tk.Label(f, text=titulo, bg="#252526", fg=color, font=("Arial", 9, "bold")).pack(fill=tk.X)
        t = scrolledtext.ScrolledText(f, bg="#1e1e1e", fg="#cccccc", font=("Consolas", 9))
        t.pack(fill=tk.BOTH, expand=True)
        return t

    def compilar(self):
        code = self.txt_edit.get("1.0", tk.END).strip()
        for p in [self.p1, self.p2, self.p3, self.p4]: p.delete("1.0", tk.END)

        if not code: return

        try:
            # --- TABLA 1: TOKENS ---
            tokens = []
            for linea in code.split('\n'):
                for p in linea.replace('(', ' ( ').replace(')', ' ) ').replace('=', ' = ').split():
                    tipo = "number" if p.replace('.','',1).isdigit() else "operator" if p in "=+-*" else "word"
                    tokens.append({"type": tipo, "value": p})
                tokens.append({"type": "newline"})
            self.p1.insert(tk.END, json.dumps(tokens, indent=4))

            # --- TABLA 2: ÁRBOL SINTÁCTICO (AST) ---
            # Usamos ast.dump con indent para que se vea como una estructura de datos
            tree = ast.parse(code)
            self.p2.insert(tk.END, ast.dump(tree, indent=4))

            # --- TABLA 3: TABLA DE SÍMBOLOS ---
            visitor = PythonToCSharp()
            visitor.visit(tree)
            # Mostramos la tabla de símbolos con formato JSON profesional
            self.p3.insert(tk.END, json.dumps(visitor.symbols, indent=4))

            # --- TABLA 4: CÓDIGO C# ---
            csharp_res = "using System;\n\nclass Program {\n    static void Main() {\n"
            csharp_res += "\n".join(visitor.csharp_lines)
            csharp_res += "\n    }\n}"
            self.p4.insert(tk.END, csharp_res)

        except Exception as e:
            self.p4.insert(tk.END, f"Error: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = CompiladorApp(root)
    root.mainloop()