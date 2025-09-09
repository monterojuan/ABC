import customtkinter as ctk
from PIL import Image, ImageTk
import joblib
import re
import os
import threading
import pywinstyles
# <<< CAMBIO: Importamos 'sys' para resolver la ruta de los archivos y para salir del programa
import sys

# --- 1. RESOLVER LA RUTA DE LOS ARCHIVOS (LA SOLUCIÓN AL FileNotFoundError) ---
# Esta función determina la ruta base, ya sea que se ejecute como .py o como .exe
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller crea una carpeta temporal y guarda la ruta en _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- 2. DEFINE AESTHETICS & CONSTANTS ---
# (Sin cambios en esta sección)
TEAL_ACCENT = "#18C6B4"
PURPLE_ACCENT = "#9B59B6"
MID_BLUE_HOVER = "#5475E3"
DARK_BACKGROUND = "#1F1F1F"
FRAME_COLOR = "#2A2A2A"
TEXT_COLOR = "#EAEAEA"
PLACEHOLDER_TEXT = "Enter request description here..."
FONT_FAMILY = "Trebuchet MS"
LOGO_FILE = "logo.png"
ICON_FILE = "icon.ico"
MODELS_DIR = 'hierarchical_models'

# --- 3. LOAD MODELS & LOGIC ---
try:
    # <<< CAMBIO: Usamos nuestra nueva función para encontrar los modelos
    pa_model_path = resource_path(os.path.join(MODELS_DIR, 'pa_router_model.joblib'))
    pa_router_model = joblib.load(pa_model_path)
    
    sector_specialist_models = {}
    models_base_path = resource_path(MODELS_DIR)
    for filename in os.listdir(models_base_path):
        if filename.startswith('sector_specialist_'):
            pa_name = filename.replace('sector_specialist_', '').replace('.joblib', '').replace('_', ' ').replace('and', '&')
            model_path = resource_path(os.path.join(MODELS_DIR, filename))
            sector_specialist_models[pa_name] = joblib.load(model_path)
    print("All hierarchical models with probability support loaded successfully.")
except FileNotFoundError:
    print(f"CRITICAL ERROR: Models not found. Please ensure the '{MODELS_DIR}' folder is included.")
    # <<< CAMBIO: Usamos sys.exit() para terminar el programa
    sys.exit()

def preprocess_text_simple(text):
    if not isinstance(text, str): return ""
    text = text.lower()
    text = re.sub(r'[^a-z\s]', '', text)
    return text

# --- 4. CREATE THE APPLICATION CLASS ---
class App(ctk.CTk):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.title("Automated Business Coordinator")
        self.geometry("900x750")
        pywinstyles.apply_style(self, "acrylic")
        ctk.set_appearance_mode("Dark")
        self.resizable(True, True)
        self.minsize(800, 600)
        
        # <<< CAMBIO: Usamos nuestra función para encontrar el ícono
        try:
            logo_pil_image = Image.open(resource_path(LOGO_FILE))
            self.logo_icon = ImageTk.PhotoImage(logo_pil_image)
            self.iconphoto(True, self.logo_icon)
        except Exception as e:
            print(f"Advertencia: No se pudo establecer el ícono de la ventana - {e}")

        self.create_widgets()

    def create_widgets(self):
        # <<< CAMBIO: Usamos nuestra función para encontrar el logo
        try:
            self.logo_image = ctk.CTkImage(light_image=Image.open(resource_path(LOGO_FILE)), size=(128, 78.5))
        except FileNotFoundError:
            self.logo_image = None
            print(f"Advertencia: {LOGO_FILE} no encontrado.")

        # ... (El resto del código de create_widgets y las demás funciones es idéntico) ...
        # Header Frame
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(pady=(15, 5), padx=30, fill="x")
        if self.logo_image:
            logo_label = ctk.CTkLabel(header_frame, image=self.logo_image, text="")
            logo_label.pack(side="left")
        
        title_label = ctk.CTkLabel(header_frame, text="Automated Business Coordinator", font=(FONT_FAMILY, 24, "bold"), text_color=TEXT_COLOR)
        title_label.pack(side="left", padx=15)
        
        separator = ctk.CTkFrame(self, height=1, fg_color="#404040")
        separator.pack(fill="x", padx=30, pady=5)

        # Input Frame
        input_frame = ctk.CTkFrame(self, fg_color="transparent")
        input_frame.pack(pady=15, padx=30, fill="both", expand=True)
        self.text_area = ctk.CTkTextbox(input_frame, font=(FONT_FAMILY, 14), border_width=1, corner_radius=10, fg_color=FRAME_COLOR, border_color="#404040", text_color=TEXT_COLOR)
        self.text_area.pack(fill="both", expand=True)
        self.add_placeholder()
        self.text_area.bind("<FocusIn>", self.clear_placeholder)
        self.text_area.bind("<FocusOut>", self.add_placeholder)

        # Button
        self.predict_button = ctk.CTkButton(self, text="Analyze Request", command=self.prediction_thread_worker, font=(FONT_FAMILY, 16, "bold"), fg_color=TEAL_ACCENT, hover_color=MID_BLUE_HOVER, height=50, corner_radius=10)
        self.predict_button.pack(pady=15, padx=30)

        # Results Container
        results_container = ctk.CTkFrame(self, fg_color="transparent")
        results_container.pack(pady=(0, 20), padx=20, fill="x")

        # Left Card (Practice Area)
        self.pa_card = ctk.CTkFrame(results_container, fg_color=FRAME_COLOR, corner_radius=10, border_width=1, border_color="#404040")
        self.pa_card.pack(side="left", fill="x", expand=True, padx=(10, 5))
        pa_card_title = ctk.CTkLabel(self.pa_card, text="Top Practice Areas", font=(FONT_FAMILY, 16, "bold"), text_color=TEAL_ACCENT, anchor="w")
        pa_card_title.pack(pady=(10, 4), padx=15, fill="x")
        self.pa_card_results = ctk.CTkLabel(self.pa_card, text="1. ...\n2. ...\n3. ...", font=(FONT_FAMILY, 14), text_color=TEXT_COLOR, anchor="nw", justify="left")
        self.pa_card_results.pack(pady=(0, 10), padx=15, fill="x")

        # Right Card (Sector)
        self.sector_card = ctk.CTkFrame(results_container, fg_color=FRAME_COLOR, corner_radius=10, border_width=1, border_color="#404040")
        self.sector_card.pack(side="left", fill="x", expand=True, padx=(5, 10))
        self.sector_card_title_var = ctk.StringVar(value="Top Sectors")
        sector_card_title = ctk.CTkLabel(self.sector_card, textvariable=self.sector_card_title_var, font=(FONT_FAMILY, 16, "bold"), text_color=PURPLE_ACCENT, anchor="w")
        sector_card_title.pack(pady=(10, 4), padx=15, fill="x")
        self.sector_card_results = ctk.CTkLabel(self.sector_card, text="Results appear here...", font=(FONT_FAMILY, 14), text_color=TEXT_COLOR, anchor="nw", justify="left", wraplength=350)
        self.sector_card_results.pack(pady=(0, 10), padx=15, fill="x")
        
    def add_placeholder(self, event=None):
        if not self.text_area.get("1.0", "end-1c"):
            self.text_area.insert("1.0", PLACEHOLDER_TEXT)
            self.text_area.configure(text_color="gray")
    def clear_placeholder(self, event=None):
        if self.text_area.get("1.0", "end-1c") == PLACEHOLDER_TEXT:
            self.text_area.delete("1.0", "end")
            self.text_area.configure(text_color=TEXT_COLOR)
    def get_top_3_string(self, model, processed_text):
        probabilities = model.predict_proba([processed_text])[0]
        classes = model.named_steps['classifier'].classes_
        results = sorted(zip(classes, probabilities), key=lambda item: item[1], reverse=True)
        top_results = results[:3]
        output_str = ""
        for i, (label, prob) in enumerate(top_results):
            output_str += f"{i+1}. {label}\n    ({prob*100:.1f}% confidence)\n"
        return output_str.strip(), top_results[0][0]
    def perform_hierarchical_prediction(self):
        description_text = self.text_area.get("1.0", "end-1c")
        if not description_text.strip() or description_text == PLACEHOLDER_TEXT:
            self.pa_card_results.configure(text="1. ...\n2. ...\n3. ...")
            self.sector_card_title_var.set("Top Sectors")
            self.sector_card_results.configure(text="Results will appear here...")
            self.predict_button.configure(state="normal", text="Analyze Request")
            return
        processed_text = preprocess_text_simple(description_text)
        pa_results_str, top_predicted_pa = self.get_top_3_string(pa_router_model, processed_text)
        self.pa_card_results.configure(text=pa_results_str)
        if top_predicted_pa in sector_specialist_models:
            self.sector_card_title_var.set(f"Top Sectors (for {top_predicted_pa})")
            specialist_model = sector_specialist_models[top_predicted_pa]
            sector_results_str, _ = self.get_top_3_string(specialist_model, processed_text)
            self.sector_card_results.configure(text=sector_results_str)
        else:
            self.sector_card_title_var.set("Sector Results")
            self.sector_card_results.configure(text=f"N/A for:\n{top_predicted_pa}")
        self.predict_button.configure(state="normal", text="Analyze Request")
    def prediction_thread_worker(self):
        self.predict_button.configure(state="disabled", text="Analyzing...")
        threading.Thread(target=self.perform_hierarchical_prediction, daemon=True).start()
#contact: montero.juan@bcg.com
# --- 5. RUN THE APPLICATION ---
if __name__ == "__main__":
    app = App()
    app.mainloop()