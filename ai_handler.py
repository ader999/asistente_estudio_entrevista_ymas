from google import genai
from PIL import Image

class AIHandler:
    def __init__(self, api_key: str):
        # Inicializando con el nuevo SDK google-genai
        self.client = genai.Client(api_key=api_key)
        self.model_id = 'gemini-3.1-pro-preview'  # Usamos el último modelo solicitado
        
        # Iniciar sesión de chat para mantener el contexto
        self.chat = self.client.chats.create(model=self.model_id)

    def generate_response(self, prompt: str, image: Image.Image = None) -> str:
        """
        Genera una respuesta utilizando la sesión de chat de Gemini.
        Mantiene el historial para que la IA recuerde la conversación.
        """
        try:
            contents = [prompt]
            if image:
                contents.append(image)
                
            response = self.chat.send_message(contents)
            return response.text
            
        except Exception as e:
            return f"Error al generar respuesta de IA: {str(e)}"
