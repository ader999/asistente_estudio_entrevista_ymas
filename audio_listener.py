import speech_recognition as sr
import pyaudio
import wave
import threading
import io

class AudioListener:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self._stop = False
        self._recording_thread = None
        self._audio_data = []

        self.chunk = 1024
        self.format = pyaudio.paInt16
        self.rate = 44100
        self.p = pyaudio.PyAudio()
        self.actual_channels = 1

    def start_listening(self):
        self._stop = False
        self._audio_data = []
        self._recording_thread = threading.Thread(target=self._record_audio, daemon=True)
        self._recording_thread.start()

    def _record_audio(self):
        try:
            default_input = self.p.get_default_input_device_info()
            channels = int(default_input['maxInputChannels'])
            if channels > 2:
                channels = 2
            elif channels < 1:
                channels = 1
        except Exception:
            channels = 1

        self.actual_channels = channels

        try:
            stream = self.p.open(format=self.format,
                                 channels=self.actual_channels,
                                 rate=self.rate,
                                 input=True,
                                 frames_per_buffer=self.chunk)
        except Exception as e:
            print(f"Error abriendo stream de audio: {e}")
            return
            
        print("Grabando audio...")
        while not self._stop:
            try:
                data = stream.read(self.chunk, exception_on_overflow=False)
                self._audio_data.append(data)
            except Exception:
                pass

        stream.stop_stream()
        stream.close()

    def stop_listening_and_transcribe(self) -> str:
        self._stop = True
        if self._recording_thread:
            self._recording_thread.join()

        print("Deteniendo grabación...")
        if not self._audio_data:
            return "No se capturó audio."

        # Guardar a un archivo wav en memoria
        wav_io = io.BytesIO()
        wf = wave.open(wav_io, 'wb')
        wf.setnchannels(self.actual_channels)
        wf.setsampwidth(self.p.get_sample_size(self.format))
        wf.setframerate(self.rate)
        wf.writeframes(b''.join(self._audio_data))
        wf.close()

        wav_io.seek(0)
        
        try:
            with sr.AudioFile(wav_io) as source:
                print("Transcribiendo...")
                audio = self.recognizer.record(source)
                
            text = self.recognizer.recognize_google(audio, language="es-ES")
            return text
        except sr.UnknownValueError:
            return "No se pudo entender el audio."
        except sr.RequestError as e:
            return f"Error en el servicio de reconocimiento: {e}"
        except Exception as e:
            return f"Error inesperado: {e}"
