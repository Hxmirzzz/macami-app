import time
import os
import threading
import json
from datetime import datetime
import requests
from io import BytesIO
import sys

# Nota: Para usar las funciones de audio, instala las dependencias:
# pip install pygame mutagen requests pydub librosa

try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    print("⚠️  pygame no disponible. Instala con: pip install pygame")

try:
    from mutagen.mp3 import MP3
    from mutagen.id3 import ID3NoHeaderError
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False
    print("⚠️  mutagen no disponible. Instala con: pip install mutagen")

try:
    import librosa
    import numpy as np
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    print("⚠️  librosa no disponible para análisis de audio. Instala con: pip install librosa")

class ProfessionalLyricsPlayer:
    def __init__(self):
        self.is_playing = False
        self.is_paused = False
        self.current_time = 0
        self.song_data = {}
        self.audio_file = None
        self.start_time = None
        self.pause_time = 0
        
        if PYGAME_AVAILABLE:
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
    
    def clear_screen(self):
        """Limpia la pantalla de la consola"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def load_audio_file(self, file_path):
        """Carga un archivo de audio local"""
        if not PYGAME_AVAILABLE:
            print("❌ pygame no disponible para reproducir audio")
            return False
            
        try:
            self.audio_file = file_path
            
            # Obtener duración del archivo
            if MUTAGEN_AVAILABLE and file_path.endswith('.mp3'):
                audio = MP3(file_path)
                duration = audio.info.length
            else:
                # Fallback: cargar con pygame para obtener info básica
                sound = pygame.mixer.Sound(file_path)
                duration = sound.get_length()
            
            self.song_data['audio_duration'] = duration
            print(f"✅ Audio cargado: {os.path.basename(file_path)} ({self.format_time(duration)})")
            return True
            
        except Exception as e:
            print(f"❌ Error cargando audio: {e}")
            return False
    
    def load_audio_url(self, url):
        """Carga audio desde URL (para APIs de música)"""
        try:
            response = requests.get(url, stream=True)
            if response.status_code == 200:
                # Guardar temporalmente
                temp_file = "temp_audio.mp3"
                with open(temp_file, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=1024):
                        f.write(chunk)
                
                result = self.load_audio_file(temp_file)
                if result:
                    self.audio_file = temp_file
                return result
            else:
                print(f"❌ Error descargando audio: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Error cargando URL: {e}")
            return False
    
    def analyze_audio_for_lyrics(self, audio_path):
        """Analiza el audio para detectar patrones que ayuden con la sincronización"""
        if not LIBROSA_AVAILABLE:
            print("⚠️  librosa no disponible para análisis avanzado")
            return None
            
        try:
            # Cargar audio
            y, sr = librosa.load(audio_path)
            
            # Detectar onset (inicio de sonidos/palabras)
            onset_frames = librosa.onset.onset_detect(y=y, sr=sr, wait=1)
            onset_times = librosa.frames_to_time(onset_frames, sr=sr)
            
            # Detectar tempo
            tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
            beat_times = librosa.frames_to_time(beats, sr=sr)
            
            return {
                'onset_times': onset_times.tolist(),
                'beat_times': beat_times.tolist(),
                'tempo': float(tempo),
                'duration': len(y) / sr
            }
            
        except Exception as e:
            print(f"❌ Error analizando audio: {e}")
            return None
    
    def load_lyrics_from_file(self, lyrics_file):
        """Carga letras desde archivo JSON o LRC"""
        try:
            if lyrics_file.endswith('.json'):
                with open(lyrics_file, 'r', encoding='utf-8') as f:
                    lyrics_data = json.load(f)
                    self.song_data.update(lyrics_data)
            
            elif lyrics_file.endswith('.lrc'):
                # Formato LRC (usado por muchos reproductores)
                lyrics = self.parse_lrc_file(lyrics_file)
                self.song_data['lyrics'] = lyrics
                
            print(f"✅ Letras cargadas desde: {lyrics_file}")
            return True
            
        except Exception as e:
            print(f"❌ Error cargando letras: {e}")
            return False
    
    def parse_lrc_file(self, lrc_file):
        """Parsea archivo LRC (formato estándar de letras sincronizadas)"""
        lyrics = []
        with open(lrc_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line.startswith('[') and ']' in line:
                    # Formato: [mm:ss.xx]texto
                    time_part = line[1:line.index(']')]
                    text_part = line[line.index(']')+1:]
                    
                    if ':' in time_part:
                        try:
                            parts = time_part.split(':')
                            minutes = int(parts[0])
                            seconds = float(parts[1])
                            timestamp = minutes * 60 + seconds
                            lyrics.append((timestamp, text_part))
                        except ValueError:
                            continue
        
        return sorted(lyrics)
    
    def create_auto_sync_lyrics(self, lyrics_text, audio_analysis=None):
        """Crea sincronización automática basada en análisis de audio"""
        lines = [line.strip() for line in lyrics_text.split('\n') if line.strip()]
        
        if audio_analysis and 'onset_times' in audio_analysis:
            # Usar detección de onset para sincronizar
            onset_times = audio_analysis['onset_times']
            synchronized_lyrics = []
            
            for i, line in enumerate(lines):
                if i < len(onset_times):
                    synchronized_lyrics.append((onset_times[i], line))
                else:
                    # Extrapolar para líneas restantes
                    if synchronized_lyrics:
                        last_time = synchronized_lyrics[-1][0]
                        estimated_time = last_time + (i - len(onset_times) + 1) * 3  # 3 seg por línea
                        synchronized_lyrics.append((estimated_time, line))
            
            return synchronized_lyrics
        else:
            # Sincronización simple basada en duración
            duration = self.song_data.get('audio_duration', len(lines) * 4)
            time_per_line = duration / len(lines)
            
            return [(i * time_per_line, line) for i, line in enumerate(lines)]
    
    def get_real_time(self):
        """Obtiene el tiempo real de reproducción"""
        if self.is_paused:
            return self.pause_time
        elif self.start_time:
            return time.time() - self.start_time + self.pause_time
        else:
            return 0
    
    def play_audio(self):
        """Reproduce el archivo de audio"""
        if not PYGAME_AVAILABLE or not self.audio_file:
            return False
            
        try:
            pygame.mixer.music.load(self.audio_file)
            pygame.mixer.music.play()
            self.start_time = time.time()
            return True
        except Exception as e:
            print(f"❌ Error reproduciendo audio: {e}")
            return False
    
    def pause_audio(self):
        """Pausa la reproducción"""
        if PYGAME_AVAILABLE:
            pygame.mixer.music.pause()
            self.is_paused = True
            self.pause_time = self.get_real_time()
    
    def resume_audio(self):
        """Reanuda la reproducción"""
        if PYGAME_AVAILABLE:
            pygame.mixer.music.unpause()
            self.is_paused = False
            self.start_time = time.time() - self.pause_time
    
    def stop_audio(self):
        """Detiene la reproducción"""
        if PYGAME_AVAILABLE:
            pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False
        self.start_time = None
        self.pause_time = 0
    
    def format_time(self, seconds):
        """Convierte segundos a formato MM:SS"""
        minutes = int(seconds // 60)
        seconds = int(seconds % 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def get_current_lyric(self):
        """Obtiene la letra actual basada en el tiempo real"""
        current_time = self.get_real_time()
        current_lyric = ""
        next_lyric = ""
        
        for i, (timestamp, lyric) in enumerate(self.song_data.get('lyrics', [])):
            if timestamp <= current_time:
                current_lyric = lyric
                if i + 1 < len(self.song_data['lyrics']):
                    next_lyric = self.song_data['lyrics'][i + 1][1]
            else:
                break
        
        return current_lyric, next_lyric
    
    def display_interface(self):
        """Muestra la interfaz principal"""
        self.clear_screen()
        
        # Header
        print("🎵" + "="*70 + "🎵")
        print(f"♪ {self.song_data.get('title', 'Canción Desconocida')}")
        print(f"🎤 {self.song_data.get('artist', 'Artista Desconocido')}")
        print("="*72)
        print()
        
        # Tiempo y progreso
        current_time = self.get_real_time()
        duration = self.song_data.get('audio_duration', 180)
        
        progress = min(current_time / duration, 1.0) if duration > 0 else 0
        bar_length = 50
        filled_length = int(bar_length * progress)
        bar = "█" * filled_length + "░" * (bar_length - filled_length)
        
        print(f"⏱️  [{bar}] {self.format_time(current_time)} / {self.format_time(duration)}")
        print()
        
        # Estado de reproducción
        status = "⏸️ PAUSADO" if self.is_paused else "▶️ REPRODUCIENDO"
        print(f"Estado: {status}")
        print()
        
        # Letras
        current, next_line = self.get_current_lyric()
        
        print("🎼 LETRAS SINCRONIZADAS:")
        print("-" * 40)
        print()
        
        if current:
            print(f"🎯 {current}")
        else:
            print("🎯 ...")
        
        if next_line:
            print(f"   {next_line}")
        
        print()
        print("-" * 40)
        print()
        print("⌨️  Controles: [ESPACIO] Pausar/Reanudar | [Q] Salir")
    
    def play_with_audio(self):
        """Reproduce la canción con audio y letras sincronizadas"""
        if not self.audio_file:
            print("❌ No hay archivo de audio cargado")
            return
        
        print("🎵 Iniciando reproducción...")
        
        if not self.play_audio():
            print("❌ Error iniciando reproducción de audio")
            return
        
        self.is_playing = True
        
        try:
            while self.is_playing:
                self.display_interface()
                
                # Verificar si la canción terminó
                if PYGAME_AVAILABLE and not pygame.mixer.music.get_busy() and not self.is_paused:
                    break
                
                time.sleep(0.1)  # Actualización más frecuente para mejor sincronización
                
        except KeyboardInterrupt:
            pass
        finally:
            self.stop_audio()
            print("\n🎵 Reproducción terminada")

# Funciones de utilidad
def create_sample_project():
    """Crea un proyecto de ejemplo"""
    player = ProfessionalLyricsPlayer()
    
    # Ejemplo de datos de canción
    sample_data = {
        "title": "Mi Canción de Ejemplo",
        "artist": "Artista Local",
        "lyrics": [
            (0, ""),
            (5, "Esta es la primera línea"),
            (10, "Aquí viene la segunda"),
            (15, "Y esta es la tercera línea"),
            (20, "El coro empieza ahora"),
            (25, "Con mucha energía"),
            (30, "Y termina así")
        ]
    }
    
    player.song_data = sample_data
    
    print("🎵 Proyecto de ejemplo creado")
    print("Para usar con audio real:")
    print("1. Coloca tu archivo MP3 en la carpeta")
    print("2. Usa player.load_audio_file('tu_archivo.mp3')")
    print("3. Ajusta las letras con timestamps reales")
    
    return player

def main():
    print("🎵 Reproductor Profesional de Letras con Audio")
    print("=" * 50)
    print()
    
    if not PYGAME_AVAILABLE:
        print("⚠️  Para funcionalidad completa, instala:")
        print("   pip install pygame mutagen librosa")
        print()
    
    print("Opciones:")
    print("1. Crear proyecto de ejemplo")
    print("2. Cargar archivo de audio")
    print("3. Instrucciones de uso")
    
    choice = input("\nElige una opción: ")
    
    if choice == "1":
        player = create_sample_project()
        input("Presiona Enter para ver demo...")
        # Demo sin audio
        player.start_time = time.time()
        player.is_playing = True
        
        try:
            for _ in range(100):  # 10 segundos de demo
                player.display_interface()
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass
    
    elif choice == "2":
        audio_file = input("Ruta del archivo de audio: ").replace('\u202a', '').strip()
        lrc_file = input("Ruta del archivo .lrc: ").replace('\u202a', '').strip()
    
        player = ProfessionalLyricsPlayer()
    
        if player.load_audio_file(audio_file) and player.load_lyrics_from_file(lrc_file):
            player.song_data['title'] = input("Título: ") or "Canción"
            player.song_data['artist'] = input("Artista: ") or "Desconocido"
    
            print("\n🎵 ¡Listo! Reproduciendo...")
            time.sleep(2)
            player.play_with_audio()
        
    elif choice == "3":
        print("\n📖 INSTRUCCIONES DE USO:")
        print("=" * 30)
        print("1. Instala dependencias: pip install pygame mutagen librosa")
        print("2. Prepara tu archivo de audio (MP3 recomendado)")
        print("3. Crea archivo de letras (.lrc o .json)")
        print("4. Usa load_audio_file() y load_lyrics_from_file()")
        print("5. Llama a play_with_audio() para reproducir")
        print("\nFormato LRC ejemplo:")
        print("[00:15.00]Primera línea de la canción")
        print("[00:20.50]Segunda línea aquí")

if __name__ == "__main__":
    main()