import customtkinter as ctk
import yt_dlp
import threading
import os
import sys
import re
import datetime

# --- CONFIGURACIÓN INICIAL ---
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

app = ctk.CTk()
app.title("Descargador de Videos")
app.geometry("600x500")

# --- Añadir ffmpeg al PATH ---
if getattr(sys, 'frozen', False):  # Si está empaquetado con PyInstaller
    ruta_base = sys._MEIPASS
else:  # Si está en modo normal (Python script)
    ruta_base = os.path.dirname(__file__)

ffmpeg_name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
ffmpeg_path = os.path.join(ruta_base, ffmpeg_name)
os.environ["PATH"] += os.pathsep + os.path.dirname(ffmpeg_path)

# --- FUNCIONES ---

def es_url_valida(url):
    return re.match(r'https?://', url)

def limpiar_nombre(nombre):
    return "".join(c for c in nombre if c.isalnum() or c in " _-").rstrip()

def registrar_descarga(url, nombre):
    with open("historial.txt", "a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now()} - {nombre} - {url}\n")

def toggle_controls(state):
    entry_url.configure(state=state)
    entry_nombre.configure(state=state)
    opcion_resolucion.configure(state=state)
    check_audio.configure(state=state)
    opcion_audio_formato.configure(state=state)
    opcion_bitrate.configure(state=state)
    btn.configure(state=state)

def descargar():
    url = entry_url.get().strip()
    nombre_archivo = limpiar_nombre(entry_nombre.get().strip())
    resolucion = opcion_resolucion.get()
    solo_audio = check_audio.get()
    formato_audio = opcion_audio_formato.get()
    bitrate = opcion_bitrate.get()

    if not url or not nombre_archivo:
        resultado.configure(text="⚠️ Completa todos los campos.")
        return

    if not es_url_valida(url):
        resultado.configure(text="❌ URL inválida.")
        return

    resultado.configure(text="⏳ Descargando...")
    progress_bar.set(0.0)
    toggle_controls("disabled")

    def hook(d):
        if d['status'] == 'downloading':
            porcentaje = d.get('_percent_str', '0%').replace('%', '').strip()
            try:
                progress = float(porcentaje) / 100
                progress_bar.set(progress)
                resultado.configure(text=f"⬇️ Descargando... {porcentaje}%")
            except:
                pass
        elif d['status'] == 'finished':
            resultado.configure(text="🔄 Procesando...")

    # Opciones base
    ydl_opts = {
        'outtmpl': f'{nombre_archivo}.%(ext)s',
        'noplaylist': True,
        'quiet': True,
        'no_warnings': True,
        'progress_hooks': [hook],
        'http_headers': {
            'User-Agent': 'Mozilla/5.0',
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.5',
            'Referer': 'https://www.youtube.com/'
        }
    }

    if solo_audio:
        ydl_opts.update({
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': formato_audio,
                'preferredquality': bitrate
            }],
        })
    else:
        # Mejor video hasta 1080 + mejor audio, o lo mejor disponible
        ydl_opts.update({
            'format': 'bv*[height<=1080]+ba/best',
            'merge_output_format': 'mp4',
        })

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)

        # Si el video descargado es menor a 1080, reescalar con ffmpeg
        height = info.get("height", 0)
        if height and height < 1080 and not solo_audio:
            resultado.configure(text="⚠️ El video no está en 1080, convirtiendo...")
            os.system(f'"{ffmpeg_path}" -i "{nombre_archivo}.mp4" -vf scale=1920:1080 "{nombre_archivo}_1080.mp4" -y')
            os.remove(f"{nombre_archivo}.mp4")
            os.rename(f"{nombre_archivo}_1080.mp4", f"{nombre_archivo}.mp4")

        resultado.configure(text=f"✅ Descargado como: {nombre_archivo}.mp4")
        registrar_descarga(url, nombre_archivo)
        progress_bar.set(1)
    except yt_dlp.utils.DownloadError:
        resultado.configure(text="❌ Enlace no válido o no disponible.")
        progress_bar.set(0)
    except Exception as e:
        resultado.configure(text=f"❌ Error: {e}")
        progress_bar.set(0)
    finally:
        toggle_controls("normal")

def start_download():
    threading.Thread(target=descargar).start()

# --- INTERFAZ ---

entry_url = ctk.CTkEntry(app, width=500, placeholder_text="🔗 Pega el enlace del video aquí")
entry_url.pack(pady=10)

entry_nombre = ctk.CTkEntry(app, width=500, placeholder_text="📁 Nombre del archivo (sin extensión)")
entry_nombre.pack(pady=10)

# Resolución
frame_res = ctk.CTkFrame(app)
frame_res.pack(pady=5)

label_res = ctk.CTkLabel(frame_res, text="📺 Resolución:")
label_res.pack(side="left", padx=5)

opcion_resolucion = ctk.CTkOptionMenu(frame_res, values=["360", "720", "1080"])
opcion_resolucion.set("1080")
opcion_resolucion.pack(side="left")

# Solo audio
check_audio = ctk.CTkCheckBox(app, text="🎵 Descargar solo audio")
check_audio.pack(pady=5)

# Formato y bitrate de audio
frame_audio = ctk.CTkFrame(app)
frame_audio.pack(pady=5)

label_audio_fmt = ctk.CTkLabel(frame_audio, text="Formato:")
label_audio_fmt.pack(side="left", padx=5)

opcion_audio_formato = ctk.CTkOptionMenu(frame_audio, values=["mp3", "m4a", "opus"])
opcion_audio_formato.set("mp3")
opcion_audio_formato.pack(side="left", padx=5)

label_bitrate = ctk.CTkLabel(frame_audio, text="Bitrate:")
label_bitrate.pack(side="left", padx=5)

opcion_bitrate = ctk.CTkOptionMenu(frame_audio, values=["128", "192", "256", "320"])
opcion_bitrate.set("192")
opcion_bitrate.pack(side="left", padx=5)

# Botón de descarga
btn = ctk.CTkButton(app, text="⬇️ Descargar", command=start_download)
btn.pack(pady=20)

# Barra de progreso
progress_bar = ctk.CTkProgressBar(app, width=400)
progress_bar.set(0)
progress_bar.pack(pady=10)

# Resultado
resultado = ctk.CTkLabel(app, text="")
resultado.pack()

# Iniciar aplicación
app.mainloop()