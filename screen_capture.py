import mss
from PIL import Image
import tkinter as tk

def capture_full_screen() -> Image.Image:
    """Captura toda la pantalla y devuelve un objeto PIL Image."""
    try:
        with mss.mss() as sct:
            monitor = sct.monitors[1]  # monitor princial
            sct_img = sct.grab(monitor)
            return Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
    except Exception as e:
        print(f"Error capture_full_screen: {e}")
        return None

class AreaCaptureOverlay:
    """
    Crea una ventana de Tkinter a pantalla completa con la captura de la pantalla
    para que el usuario seleccione el área sin depender de transparencias del OS.
    """
    def __init__(self, callback):
        self.callback = callback
        
        # Primero tomamos la captura de toda la pantalla para usarla de fondo
        self.full_screen_img = capture_full_screen()
        
        self.root = tk.Toplevel()
        # Hacerla a pantalla completa y quitar bordes
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.root.config(cursor="cross")

        self.canvas = tk.Canvas(self.root, cursor="cross", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        if self.full_screen_img:
            from PIL import ImageTk
            self.tk_img = ImageTk.PhotoImage(self.full_screen_img)
            self.canvas.create_image(0, 0, anchor="nw", image=self.tk_img)
        else:
            self.root.configure(background='black')
            self.root.attributes("-alpha", 0.3)  # Opacidad de fallback

        self.start_x = None
        self.start_y = None
        self.rect = None

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.root.bind("<Escape>", self.on_cancel)

    def on_press(self, event):
        self.start_x = self.canvas.canvasx(event.x)
        self.start_y = self.canvas.canvasy(event.y)
        self.rect = self.canvas.create_rectangle(
            self.start_x, self.start_y, self.start_x, self.start_y, outline='red', width=2
        )

    def on_drag(self, event):
        cur_x = self.canvas.canvasx(event.x)
        cur_y = self.canvas.canvasy(event.y)
        if self.rect:
            self.canvas.coords(self.rect, self.start_x, self.start_y, cur_x, cur_y)

    def on_release(self, event):
        end_x = self.canvas.canvasx(event.x)
        end_y = self.canvas.canvasy(event.y)

        x1 = min(self.start_x, end_x)
        y1 = min(self.start_y, end_y)
        x2 = max(self.start_x, end_x)
        y2 = max(self.start_y, end_y)

        self.root.destroy()

        if abs(x2 - x1) > 10 and abs(y2 - y1) > 10:
            if hasattr(self, 'full_screen_img') and self.full_screen_img:
                # Recortamos la captura original 
                image = self.full_screen_img.crop((int(x1), int(y1), int(x2), int(y2)))
                self.callback(image)
            else:
                image = self.capture_area(int(x1), int(y1), int(x2), int(y2))
                self.callback(image)
        else:
            self.callback(None)

    def on_cancel(self, event):
        self.root.destroy()
        self.callback(None)

    def capture_area(self, x1, y1, x2, y2) -> Image.Image:
        try:
            with mss.mss() as sct:
                # El bbox debe ser un diccionario o tupla (left, top, width, height)
                monitor = {"top": y1, "left": x1, "width": x2 - x1, "height": y2 - y1}
                sct_img = sct.grab(monitor)
                return Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
        except Exception as e:
            print(f"Error capture_area: {e}")
            return None
