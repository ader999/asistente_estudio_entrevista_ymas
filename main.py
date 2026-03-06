import tkinter as tk
from tkinter import scrolledtext, font, messagebox
import threading
import time
from dotenv import load_dotenv
import os

from ai_handler import AIHandler
from screen_capture import capture_full_screen, AreaCaptureOverlay
from audio_listener import AudioListener
from pynput import keyboard

# Cargar variables de entorno
load_dotenv()

class InterviewAssistantApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Interview Assistant")
        self.root.geometry("600x800")
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.85)  # Transparencia de la ventana flotante
        
        # UI Elements
        self.setup_ui()
        
        # Modules
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key or api_key == "tu_api_key_aqui":
            self.root.after(500, lambda: messagebox.showwarning("Advertencia", "No se encontró GOOGLE_API_KEY en el archivo .env.\nLa IA no funcionará hasta que lo configures."))
            self.ai_handler = None
        else:
            self.ai_handler = AIHandler(api_key)
            
        self.audio_listener = AudioListener()
        
        # Global Hotkeys
        self.hotkey_listener = keyboard.GlobalHotKeys({
            '<ctrl>+c': self.on_full_screen_capture,
            '<ctrl>+<shift>+c': self.on_area_capture
        })
        self.hotkey_listener.start()
        
        self.is_listening = False

    def setup_ui(self):
        main_frame = tk.Frame(self.root, bg="#1e1e1e")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Header
        header_frame = tk.Frame(main_frame, bg="#2d2d2d", pady=10)
        header_frame.pack(fill=tk.X)
        header_label = tk.Label(header_frame, text="Asistente de Inteligencia Artificial", fg="white", bg="#2d2d2d", font=("Arial", 14, "bold"))
        header_label.pack()

        # Chat Area
        self.chat_area = scrolledtext.ScrolledText(main_frame, wrap=tk.WORD, bg="#252526", fg="#d4d4d4", font=("Consolas", 11), padx=10, pady=10)
        self.chat_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.chat_area.config(state=tk.DISABLED)

        # Input Area
        self.input_frame = tk.Frame(main_frame, bg="#252526", pady=5, padx=10)
        self.input_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.text_input = tk.Text(self.input_frame, height=3, wrap=tk.WORD, bg="#333333", fg="white", font=("Consolas", 11), insertbackground="white")
        self.text_input.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        self.text_input.bind('<Return>', self.on_enter_pressed)
        
        self.btn_send = tk.Button(self.input_frame, text="Enviar", bg="#007acc", fg="white", font=("Arial", 10, "bold"), command=self.send_user_message)
        self.btn_send.pack(side=tk.RIGHT, fill=tk.Y)

        # Controls
        control_frame = tk.Frame(main_frame, bg="#1e1e1e", pady=10)
        control_frame.pack(fill=tk.X, side=tk.BOTTOM)

        # Botones de captura manual
        btn_frame = tk.Frame(control_frame, bg="#1e1e1e")
        btn_frame.pack(pady=5)
        
        self.btn_full_cap = tk.Button(btn_frame, text="Captura Completa", bg="#5cb85c", fg="white", font=("Arial", 10, "bold"), command=self.on_full_screen_capture)
        self.btn_full_cap.pack(side=tk.LEFT, padx=5)

        self.btn_area_cap = tk.Button(btn_frame, text="Captura Área", bg="#f0ad4e", fg="white", font=("Arial", 10, "bold"), command=self.on_area_capture)
        self.btn_area_cap.pack(side=tk.LEFT, padx=5)

        self.listen_btn = tk.Button(control_frame, text="Escuchar Entrevistador", bg="#007acc", fg="white", font=("Arial", 12, "bold"), command=self.toggle_listening)
        self.listen_btn.pack(pady=5)
        
        info_label = tk.Label(control_frame, text="Atajos: Ctrl+C (Completa) | Ctrl+Shift+C (Área)", bg="#1e1e1e", fg="#808080")
        info_label.pack()

    def on_enter_pressed(self, event):
        # Evitar el salto de línea normal de Tkinter si no se presiona Shift
        if not event.state & 0x0001:  # 0x0001 es Shift
            self.send_user_message()
            return "break" # Detiene la propagación del evento, y así no inserta \n

    def send_user_message(self):
        text = self.text_input.get("1.0", tk.END).strip()
        if text:
            self.text_input.delete("1.0", tk.END)
            self.add_message("Usuario", text, "lightblue")
            
            if not self.ai_handler:
                self.add_message("Sistema", "Error: Falta GOOGLE_API_KEY", "red")
                return
                
            self.add_message("Sistema", "Procesando mensaje con IA...", "yellow")
            
            def run_ai():
                response = self.ai_handler.generate_response(text)
                self.add_message("Asistente IA", response, "green")
                
            threading.Thread(target=run_ai, daemon=True).start()

    def add_message(self, sender, message, color="white"):
        self.root.after(0, self._add_message_thread_safe, sender, message, color)

    def _add_message_thread_safe(self, sender, message, color):
        self.chat_area.config(state=tk.NORMAL)
        
        # Sender Header
        sender_tag = f"sender_{color}"
        self.chat_area.tag_config(sender_tag, font=("Consolas", 12, "bold"), foreground=color, spacing3=5)
        self.chat_area.insert(tk.END, f"{sender}:\n", sender_tag)
        
        # Parse and insert message content
        self._insert_markdown(message, color)
        
        self.chat_area.insert(tk.END, "\n\n")
        self.chat_area.yview(tk.END)
        self.chat_area.config(state=tk.DISABLED)

    def _insert_markdown(self, text, base_color):
        import re
        
        # Set up tags dynamically for this base color
        normal_tag = f"md_normal_{base_color}"
        bold_tag = f"md_bold_{base_color}"
        italic_tag = f"md_italic_{base_color}"
        h1_tag = f"md_h1_{base_color}"
        h2_tag = f"md_h2_{base_color}"
        h3_tag = f"md_h3_{base_color}"
        
        self.chat_area.tag_config(normal_tag, font=("Consolas", 11), foreground=base_color, spacing1=2, spacing3=2)
        self.chat_area.tag_config(bold_tag, font=("Consolas", 11, "bold"), foreground=base_color, spacing1=2, spacing3=2)
        self.chat_area.tag_config(italic_tag, font=("Consolas", 11, "italic"), foreground=base_color, spacing1=2, spacing3=2)
        self.chat_area.tag_config(h1_tag, font=("Consolas", 16, "bold"), foreground=base_color, spacing1=8, spacing3=4)
        self.chat_area.tag_config(h2_tag, font=("Consolas", 14, "bold"), foreground=base_color, spacing1=6, spacing3=3)
        self.chat_area.tag_config(h3_tag, font=("Consolas", 12, "bold"), foreground=base_color, spacing1=4, spacing3=2)
        
        # Common tags (code styles don't depend much on message color, usually fixed)
        code_tag = "md_code"
        codeblock_tag = "md_codeblock"
        self.chat_area.tag_config(code_tag, font=("Consolas", 11), background="#333333", foreground="#5eb1ff")
        self.chat_area.tag_config(codeblock_tag, font=("Consolas", 11), background="#1e1e1e", foreground="#dcdcdc", lmargin1=20, lmargin2=20, rmargin=20, spacing1=5, spacing3=5)
        
        # Clean up common HTML tags that might be generated by the AI
        text = text.replace('<br>', '\n').replace('<br/>', '\n').replace('<br />', '\n')
        
        # 1. Split text by code blocks
        blocks = re.split(r'(```.*?```)', text, flags=re.DOTALL)
        
        for block in blocks:
            if block.startswith('```') and block.endswith('```'):
                # Handle code block
                code_content = block[3:-3]
                if code_content.startswith('\n'):
                    code_content = code_content[1:]
                
                language = "python"
                res_content = code_content
                if '\n' in code_content:
                    first_line, rest = code_content.split('\n', 1)
                    if not ' ' in first_line.strip() and first_line.strip() != '':
                        language = first_line.strip()
                        res_content = rest
                
                res_content = res_content.rstrip()
                self.chat_area.insert(tk.END, "\n", codeblock_tag)
                
                try:
                    import pygments
                    from pygments import lex
                    from pygments.lexers import get_lexer_by_name
                    from pygments.styles import get_style_by_name
                    
                    try:
                        lexer = get_lexer_by_name(language)
                    except pygments.util.ClassNotFound:
                        lexer = get_lexer_by_name("python")
                        
                    style = get_style_by_name("monokai")
                    
                    for token_type, val in lex(res_content, lexer):
                        st = style.style_for_token(token_type)
                        color = st['color']
                        if not color:
                            color = "#f8f8f2"
                        elif not color.startswith("#"):
                            color = f"#{color}"
                            
                        bold = st['bold']
                        italic = st['italic']
                        
                        tag_name = f"pyg_{color}_{bold}_{italic}"
                        font_spec = ["Consolas", 11]
                        if bold:
                            font_spec.append("bold")
                        if italic:
                            font_spec.append("italic")
                            
                        self.chat_area.tag_config(tag_name, foreground=color, font=tuple(font_spec))
                        self.chat_area.tag_raise(tag_name, codeblock_tag)
                        self.chat_area.insert(tk.END, val, (codeblock_tag, tag_name))
                except ImportError:
                    self.chat_area.insert(tk.END, res_content, codeblock_tag)
                                        
                self.chat_area.insert(tk.END, "\n", codeblock_tag)
            elif block:
                # Handle block-level formatting (Headers) + inline formatting
                self._insert_text_with_headers(block, normal_tag, bold_tag, italic_tag, code_tag, h1_tag, h2_tag, h3_tag)

    def _insert_text_with_headers(self, text, normal_tag, bold_tag, italic_tag, code_tag, h1_tag, h2_tag, h3_tag):
        lines = text.split('\n')
        for i, line in enumerate(lines):
            stripped_line = line.lstrip()
            if stripped_line.startswith('# '):
                self._insert_inline_markdown(stripped_line[2:], h1_tag, h1_tag, h1_tag, code_tag)
            elif stripped_line.startswith('## '):
                self._insert_inline_markdown(stripped_line[3:], h2_tag, h2_tag, h2_tag, code_tag)
            elif stripped_line.startswith('### '):
                self._insert_inline_markdown(stripped_line[4:], h3_tag, h3_tag, h3_tag, code_tag)
            elif stripped_line.startswith('#### '):
                self._insert_inline_markdown(stripped_line[5:], h3_tag, h3_tag, h3_tag, code_tag)
            elif stripped_line.startswith('##### '):
                self._insert_inline_markdown(stripped_line[6:], h3_tag, h3_tag, h3_tag, code_tag)
            else:
                self._insert_inline_markdown(line, normal_tag, bold_tag, italic_tag, code_tag)
            
            if i < len(lines) - 1:
                self.chat_area.insert(tk.END, '\n', normal_tag)

    def _insert_inline_markdown(self, text, normal_tag, bold_tag, italic_tag, code_tag):
        import re
        # Match inline code, bold, and italic regex
        # Supports both **bold** and __bold__, as well as *italic* and _italic_
        pattern = re.compile(r'(?P<code>`[^`]+`)|(?P<bold>\*\*[^*]+\*\*|__[^_]+__)|(?P<italic>\*[^*]+\*|_[^_]+_)')
        
        last_end = 0
        for match in pattern.finditer(text):
            # Normal text before match
            self.chat_area.insert(tk.END, text[last_end:match.start()], normal_tag)
            
            if match.group('code'):
                content = match.group('code')[1:-1]
                self.chat_area.insert(tk.END, content, code_tag)
            elif match.group('bold'):
                content = match.group('bold')[2:-2]
                self.chat_area.insert(tk.END, content, bold_tag)
            elif match.group('italic'):
                content = match.group('italic')[1:-1]
                self.chat_area.insert(tk.END, content, italic_tag)
                
            last_end = match.end()
            
        # Add remaining text
        self.chat_area.insert(tk.END, text[last_end:], normal_tag)

    def temporarily_hide_window(self):
        """Oculta la ventana antes de tomar la captura para ser indetectable."""
        self.root.withdraw()
        self.root.update()
        time.sleep(0.2) # Breve pausa para asegurar que el SO la quitó de la pantalla

    def reshow_window(self):
        """Muestra la ventana después."""
        self.root.deiconify()
        self.root.attributes("-topmost", True)
        self.root.update()

    def process_capture_and_ask_ai(self, image):
        if not self.ai_handler:
            self.add_message("Sistema", "Error: Falta GOOGLE_API_KEY", "red")
            return
            
        self.add_message("Sistema", "Procesando imagen con IA...", "yellow")
        
        def run_ai():
            prompt = (
                "Eres un ingeniero de software experto ayudándome en una entrevista técnica. "
                "Te proveo una captura de pantalla de mi entorno. "
                "Identifica el problema técnico o la pregunta (puede ser código, un enunciado o arquitectura). "
                "Dame la salida de código requerida y explica SECUENCIALMENTE cómo se resuelve. "
                "MUY IMPORTANTE: Aparte de explicar, DEBES MOSTRAR EL RESULTADO FINAL O LA SALIDA DEL CÓDIGO de forma explícita. "
                "Haz un énfasis especial en el resultado para que se vea de manera MUY CLARA y se identifique inmediatamente (por ejemplo, usando un bloque destacado o un encabezado de Markdown como '### RESULTADO / SALIDA'). "
                "Sé claro, directo y profesional. Usa formato Markdown (negritas, cursivas, y bloques de código) para hacer tu respuesta más legible."
            )
            response = self.ai_handler.generate_response(prompt, image=image)
            self.add_message("Asistente IA", response, "green")
            
        threading.Thread(target=run_ai, daemon=True).start()

    def on_full_screen_capture(self):
        """Llamado en un hilo secundario por pynput"""
        # Para interactuar con Tkinter de forma segura, agendamos en el hilo principal
        self.root.after(0, self._handle_full_screen_capture)

    def _handle_full_screen_capture(self):
        self.temporarily_hide_window()
        image = capture_full_screen()
        self.reshow_window()
        
        if image:
            self.add_message("Sistema", "Captura de pantalla completa tomada.", "cyan")
            self.process_capture_and_ask_ai(image)
        else:
            self.add_message("Sistema", "Error al tomar captura.", "red")

    def on_area_capture(self):
        self.root.after(0, self._handle_area_capture)

    def _handle_area_capture(self):
        self.temporarily_hide_window()
        
        def on_capture_done(image):
            self.reshow_window()
            if image:
                self.add_message("Sistema", "Captura de área tomada.", "cyan")
                self.process_capture_and_ask_ai(image)
            else:
                self.add_message("Sistema", "Captura cancelada.", "yellow")

        overlay = AreaCaptureOverlay(on_capture_done)

    def toggle_listening(self):
        if not self.is_listening:
            self.is_listening = True
            self.listen_btn.config(text="Detener Escucha", bg="#d9534f")
            self.add_message("Sistema", "Escuchando al entrevistador...", "yellow")
            self.audio_listener.start_listening()
        else:
            self.is_listening = False
            self.listen_btn.config(text="Procesando...", bg="#f0ad4e", state=tk.DISABLED)
            threading.Thread(target=self._transcribe_thread, daemon=True).start()

    def _transcribe_thread(self):
        transcript = self.audio_listener.stop_listening_and_transcribe()
        self.root.after(0, self._handle_audio_result, transcript)

    def _handle_audio_result(self, transcript):
        self.listen_btn.config(text="Escuchar Entrevistador", bg="#007acc", state=tk.NORMAL)
        
        if transcript:
            self.add_message("Entrevistador", transcript, "white")
            self.process_audio_prompt(transcript)
        else:
            self.add_message("Sistema", "No se detectó audio claro o se canceló.", "red")

    def process_audio_prompt(self, transcript):
        if not self.ai_handler:
            return
            
        self.add_message("Sistema", "Procesando pregunta con IA...", "yellow")
        
        def run_ai():
            prompt = (
                f"El entrevistador dijo lo siguiente durante la entrevista: '{transcript}'. "
                "Crea una solución técnica para este problema. Plantea el código necesario y explica "
                "detalladamente cómo se resuelve lo que me piden. "
                "Usa formato Markdown (negritas, cursivas, y bloques de código) para tu respuesta."
            )
            # Aquí podríamos tomar una captura y enviarla también, pero de momento es solo texto
            response = self.ai_handler.generate_response(prompt)
            self.add_message("Asistente IA", response, "green")
            
        threading.Thread(target=run_ai, daemon=True).start()

if __name__ == "__main__":
    root = tk.Tk()
    app = InterviewAssistantApp(root)
    root.mainloop()

